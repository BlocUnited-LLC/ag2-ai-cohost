# Windows launcher for OBS

Use the launcher when you want to control the cohost while OBS or your editor
has focus. It starts both local services, updates the existing overlay link and
opens the controls. You choose when to start the paid conversation.

## First use

1. Complete the [setup](../README.md#quick-start) and the [OBS walkthrough](first-stream.md).
   Name the Browser Source **AG2 Cohost**, enable **Control audio via OBS**, and
   use the normal local overlay URL from **Copy overlay URL**. Keep the control
   page off your broadcast because it displays a private link.
2. In OBS, open **Tools → WebSocket Server Settings** and enable the server.
   Keep authentication enabled. The launcher reads the port and password from
   your current Windows user's OBS settings and connects to the local machine.
3. Stop the previous conversation and both standalone services. Leave the right
   scene collection selected in OBS. Run this command from the repository root
   in PowerShell, in place of the two server commands.

   ```powershell
   .\ag2-backend\.venv\Scripts\python.exe .\ag2-backend\studio.py
   ```

4. Pick your mic, leave browser monitoring off if OBS plays the cohost, and click
   **Start cohost**. Test before broadcasting. If the launcher reports a shortcut
   conflict, free the combination in the other app and restart the launcher.

## While you stream

| Shortcut | Result |
| --- | --- |
| **Ctrl+Alt+J** | Cut off the current reply and keep listening. |
| **Ctrl+Alt+L** | Enter chat-only mode. Cut off the reply, pause input to the cohost and suppress late audio and captions. Press again to restore the previous mic setting. |

Your OBS microphone stays independent. The controls show **Chat only** while
paused. The launcher also requests a brief local confirmation with Windows
capture exclusion. Check a test recording before relying on that exclusion.
Clicking **Unmute microphone** in the browser explicitly resumes listening.
Chat-only mode keeps the provider session open. Use **Stop cohost** to end it.

For separate OBS controls, use **Settings → Hotkeys** and find **AG2 Cohost**.
You can assign **Ctrl+Alt+M** to both mute and unmute the source, and
**Ctrl+Alt+H** to both show and hide it in your scene. These OBS bindings
affect what you broadcast. They do not pause the conversation.

Closing OBS disconnects the launcher and ends the session. To leave OBS open,
stop the cohost and press **Ctrl+C** in the launcher terminal. On the next run
the launcher can open OBS from its standard installation directory. If you use
a custom installation, start OBS first.
