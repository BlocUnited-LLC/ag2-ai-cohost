import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from realtime_over_webrtc.main import DEFAULT_AGENT_PROMPT, DEFAULT_MODEL, build_system_message
import studio


class PromptTests(unittest.TestCase):
    def test_sample_and_default_greet_once_and_custom_prompt_is_preserved(self):
        sample = Path(__file__).resolve().parents[1] / "OAI_CONFIG_LIST_sample"
        config = json.loads(sample.read_text(encoding="utf-8"))[0]
        self.assertEqual(config["model"], DEFAULT_MODEL)
        self.assertEqual(config["agent_prompt"], DEFAULT_AGENT_PROMPT)
        for entry in ({}, config):
            prompt = build_system_message(entry)
            self.assertEqual(prompt.count("Hey, I'm live!"), 1)
            self.assertIn("first spoken reply", prompt)
            self.assertIn("without repeating the greeting", prompt)
        custom = build_system_message({"agent_prompt": "Speak quietly."})
        self.assertTrue(custom.startswith("Speak quietly."))
        self.assertNotIn("Hey, I'm live!", custom)


class StudioTests(unittest.IsolatedAsyncioTestCase):
    async def test_hotkeys_need_an_active_controller_and_do_not_start_or_stop(self):
        manager = SimpleNamespace(controller=object(), status="idle", muted=False,
                                  chat_only=False, command=AsyncMock())
        notice = Mock()
        await studio.command(manager, "L", notice)
        manager.command.assert_not_awaited()
        manager.status = "running"
        await studio.command(manager, "J", notice)
        manager.command.assert_awaited_once_with(manager.controller, {"type": "interrupt"})
        for paused in (False, True):
            manager.chat_only = paused
            await studio.command(manager, "L", notice)
            manager.command.assert_awaited_with(
                manager.controller, {"type": "chat_only", "enabled": not paused}
            )
        manager.command.reset_mock()
        manager.controller = None
        await studio.command(manager, "J", notice)
        manager.command.assert_not_awaited()

    async def test_refresh_changes_only_a_local_overlay_url(self):
        manager = SimpleNamespace(viewer_token="dummy/test")
        ws = object()
        source = {"inputKind": "browser_source", "inputSettings": {}}
        with patch.object(studio, "request", new_callable=AsyncMock, return_value=source) as rpc:
            for url in ("https://example.org/overlay", "http://localhost:3001/control",
                        "http://localhost:3001/overlay?diagnostics=1", "http://127.0.0.1:8000/overlay"):
                source["inputSettings"]["url"] = url
                with self.assertRaises(RuntimeError):
                    await studio.refresh_overlay(ws, manager)
                rpc.assert_awaited_once_with(ws, "GetInputSettings", inputName="AG2 Cohost")
                rpc.reset_mock()
            source["inputSettings"]["url"] = "http://localhost:3001/overlay#token=old"
            await studio.refresh_overlay(ws, manager)
            expected = "http://localhost:3001/overlay#token=dummy%2Ftest"
            rpc.assert_awaited_with(ws, "SetInputSettings", inputName="AG2 Cohost",
                                    inputSettings={"url": expected}, overlay=True)
            rpc.reset_mock()
            source["inputSettings"]["url"] = expected
            await studio.refresh_overlay(ws, manager)
            self.assertEqual(rpc.await_count, 1)
