"""Start the local AG2 cohost, reconnect its OBS overlay, and handle show controls."""
import asyncio
import base64
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import urllib.parse
import uuid
import webbrowser

import uvicorn
from websockets.asyncio.client import connect


BACKEND = Path(__file__).resolve().parent
PROJECT = BACKEND.parent
CONTROL = "http://localhost:3001/control"
SOURCE = "AG2 Cohost"


def note(message):
    if sys.stdout:
        print(message, flush=True)


def show_error(message):
    user.MessageBoxW(None, message, "AG2 Cohost", 0x30)


def listening(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return True
    except OSError:
        return False


def open_controls():
    webbrowser.open(CONTROL, new=1)


async def connect_obs():
    config_path = Path(os.environ["APPDATA"]) / "obs-studio/plugin_config/obs-websocket/config.json"
    if not config_path.is_file():
        raise RuntimeError("Enable the OBS WebSocket server in OBS first.")
    config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    port = int(config["server_port"])
    if not listening(port):
        obs = Path(os.environ["ProgramFiles"]) / "obs-studio/bin/64bit/obs64.exe"
        running = subprocess.check_output(
            ["tasklist.exe", "/FI", "IMAGENAME eq obs64.exe", "/NH"],
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if b"obs64.exe" not in running.lower():
            if not obs.is_file():
                raise RuntimeError("Open OBS and enable its WebSocket server first.")
            subprocess.Popen([str(obs)], cwd=obs.parent)
        for _ in range(90):
            if listening(port):
                break
            await asyncio.sleep(1)
        else:
            raise RuntimeError("OBS did not respond. Check its WebSocket settings.")
    ws = await connect(f"ws://127.0.0.1:{port}", open_timeout=6, close_timeout=2)
    try:
        hello = json.loads(await asyncio.wait_for(ws.recv(), 6))["d"]
        identity = {"rpcVersion": 1, "eventSubscriptions": 0}
        if "authentication" in hello:
            auth = hello["authentication"]

            def digest(value):
                return base64.b64encode(sha256(value.encode()).digest()).decode()

            secret = digest(config["server_password"] + auth["salt"])
            identity["authentication"] = digest(secret + auth["challenge"])
        await ws.send(json.dumps({"op": 1, "d": identity}))
        if json.loads(await asyncio.wait_for(ws.recv(), 6))["op"] != 2:
            raise RuntimeError("OBS could not authenticate the local connection.")
        return ws
    except BaseException:
        await ws.close()
        raise


async def request(ws, kind, **data):
    rid = str(uuid.uuid4())
    payload = {"requestType": kind, "requestId": rid, "requestData": data}
    await ws.send(json.dumps({"op": 6, "d": payload}))
    while True:
        reply = json.loads(await asyncio.wait_for(ws.recv(), 8))
        if reply["op"] == 7 and reply["d"]["requestId"] == rid:
            break
    result = reply["d"]
    if not result["requestStatus"]["result"]:
        raise RuntimeError(f"OBS could not run {kind}. Check the AG2 Cohost source in the active scene collection.")
    return result.get("responseData", {})


async def refresh_overlay(ws, manager):
    settings = await request(ws, "GetInputSettings", inputName=SOURCE)
    source = settings["inputSettings"]
    if settings["inputKind"] != "browser_source" or source.get("is_local_file"):
        raise RuntimeError("Set up AG2 Cohost as a Browser Source with the overlay URL.")
    current = source.get("url", "")
    parsed = urllib.parse.urlsplit(current)
    if (parsed.scheme != "http" or parsed.netloc not in ("localhost:3001", "127.0.0.1:3001")
            or parsed.path != "/overlay" or parsed.query):
        raise RuntimeError("Paste the local overlay URL into AG2 Cohost before using the launcher.")
    # Only refresh the local overlay fragment, preserving the source's other settings.
    fragment = urllib.parse.urlencode({"token": manager.viewer_token})
    url = parsed._replace(fragment=fragment).geturl()
    if current != url:
        await request(ws, "SetInputSettings", inputName=SOURCE, inputSettings={"url": url}, overlay=True)
    note("Overlay connected to this backend.")


async def command(manager, key, notice):
    controller = manager.controller
    if controller is None or manager.status != "running":
        notice.display("Open the controls and start the cohost first")
        return
    if key == "J":
        await manager.command(controller, {"type": "interrupt"})
        message = "Reply stopped"
    elif key == "L":
        await manager.command(controller, {"type": "chat_only", "enabled": not manager.chat_only})
        if manager.chat_only:
            message = "CHAT ONLY  |  Cohost paused  |  Ctrl + Alt + L to resume"
        elif manager.muted:
            message = "Chat only off  |  Microphone still muted"
        else:
            message = "Cohost listening  |  Ctrl + Alt + L for chat only"
    else:
        return
    if manager.status != "running":
        message = "Cohost stopped  |  Check the control page"
    note(message)
    notice.display(message)


async def run_keys(manager, ws, reopen, node, serve):
    from studio_notice import Notice
    notice = Notice()
    registered = []
    try:
        for key in ("J", "L"):
            # MOD_CONTROL | MOD_ALT | MOD_NOREPEAT. No keyboard hook or text capture.
            if user.RegisterHotKey(None, ord(key), 0x4003, ord(key)):
                registered.append(key)
                note("Registered Ctrl+Alt+" + key)
            else:
                note("Shortcut unavailable: Ctrl+Alt+" + key)
                await asyncio.to_thread(show_error, f"Ctrl+Alt+{key} is in use by another app.")
        msg = wintypes.MSG()
        while ws.close_code is None and not serve.done():
            if node.poll() is not None:
                raise RuntimeError("The web server exited.")
            notice.poll()
            if kernel.WaitForSingleObject(reopen, 0) == 0:
                await refresh_overlay(ws, manager)
                if manager.controller is None:
                    open_controls()
            while user.PeekMessageW(ctypes.byref(msg), None, 0x0312, 0x0312, 1):
                if chr(msg.wParam) in registered:
                    try:
                        await command(manager, chr(msg.wParam), notice)
                    except Exception as exc:
                        note("Shortcut failed: " + type(exc).__name__)
                        notice.display("Check the cohost controls  |  Shortcut unavailable")
            await asyncio.sleep(0.04)
    finally:
        notice.close()
        for key in registered:
            user.UnregisterHotKey(None, ord(key))


async def run(reopen):
    if listening(3001) or listening(5050):
        raise RuntimeError("A separate local server is using port 3001 or 5050. Close that cohost instance before relaunching.")
    from realtime_over_webrtc.main import app
    node_path = shutil.which("node.exe")
    if not node_path or not (PROJECT / "node_modules/express").is_dir():
        raise RuntimeError("Install Node and run npm install before launching.")
    ws = await connect_obs()
    node = None
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=5050,
                                         log_config=None, access_log=False, timeout_graceful_shutdown=4))
    serve = asyncio.create_task(server.serve())
    try:
        for _ in range(100):
            if server.started:
                break
            if serve.done():
                await serve
                raise RuntimeError("The AG2 backend exited during startup.")
            await asyncio.sleep(0.1)
        if not server.started:
            raise RuntimeError("Timed out starting the local AG2 backend.")
        env = dict(os.environ, HOST="127.0.0.1", PORT="3001",
                   AG2_BACKEND_URL="http://127.0.0.1:5050", COHOST_WATCH_LAUNCHER="1")
        node = subprocess.Popen([node_path, "server.js"], cwd=PROJECT, env=env,
                                creationflags=subprocess.CREATE_NO_WINDOW, stdin=subprocess.PIPE,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            if node.poll() is not None:
                raise RuntimeError("The cohost web server exited during startup.")
            if listening(3001):
                break
            await asyncio.sleep(0.1)
        else:
            raise RuntimeError("Timed out starting the cohost web server.")
        manager = app.state.cohost
        await refresh_overlay(ws, manager)
        if manager.controller is None:
            open_controls()
        await run_keys(manager, ws, reopen, node, serve)
    finally:
        await ws.close()
        if node is not None and node.poll() is None:
            node.stdin.close()
            try:
                node.wait(timeout=3)
            except subprocess.TimeoutExpired:
                node.terminate()
                node.wait(timeout=5)
        server.should_exit = True
        await serve


def main():
    if sys.platform != "win32":
        raise SystemExit("Use the two service commands in the README on macOS or Linux.")
    global kernel, user
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    user = ctypes.WinDLL("user32", use_last_error=True)
    kernel.CreateEventW.restype = wintypes.HANDLE
    kernel.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.SetEvent.argtypes = [wintypes.HANDLE]
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    ctypes.set_last_error(0)
    event = kernel.CreateEventW(None, False, False, r"Local\AG2CohostLaunch")
    if not event:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if ctypes.get_last_error() == 183:
            kernel.SetEvent(event)
            return
        os.chdir(BACKEND)
        asyncio.run(run(event))
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        note("Stopped: " + type(exc).__name__)
        detail = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
        show_error(f"Could not start or maintain the cohost. {detail}\nCheck OBS, then open AG2 Cohost again.")
    finally:
        kernel.CloseHandle(event)


if __name__ == "__main__":
    main()
