# Your first stream with AG2 AI Cohost

You can talk to the cohost in your browser first. You only need OBS Studio when you want the avatar and voice in a recording or livestream.

## 1. Try the cohost without streaming

1. Follow [Quick start](../README.md#quick-start) to install and start the cohost. The current setup requires Node.js, Python, Git, and your own OpenAI API key. Keep both startup terminals open.
2. In Chrome or Edge, open the [cohost controls](http://localhost:3001/control). Put on headphones, choose your microphone, and turn on **Monitor audio in this browser** so you can hear the reply.
3. Click **Start cohost**, allow microphone access, and say hello. Check that you hear a reply and see the avatar speak. Click **Stop cohost** when done.

Opening the control page does not start a paid session. **Start cohost** opens the AI connection and can incur charges on your OpenAI account.

## 2. Add it to OBS

[OBS Studio](https://obsproject.com/download) is a free app that combines what you want people to see and hear. A **scene** is a layout, and a **source** is one item in it, such as a camera or the cohost. If you have never opened OBS before, run its setup wizard and start with the default scene. The [official OBS quick start](https://obsproject.com/kb/quick-start-guide) shows where to find **Scenes**, **Sources**, and the **Audio Mixer**.

1. **In Cohost:** With both services running, open the control page and click **Copy overlay URL**. Turn off **Monitor audio in this browser** so OBS is the only app playing the cohost into your recording.
2. **In OBS:** Select the scene you want to use. At the bottom of the OBS window, choose **Sources → + → Browser → Create new**. Name it **AG2 Cohost**. A [Browser Source](https://obsproject.com/kb/browser-source) displays a web page inside OBS.
3. **In the source settings:** Leave **Local file** unchecked. Paste the entire copied link into **URL**. Set **Width** to **1280** and **Height** to **720**, turn on **Control audio via OBS**, and click **OK**.
4. **In the OBS preview:** Drag the avatar into place. If something covers it, move **AG2 Cohost** above that item in the **Sources** list.

Keep the overlay link private. Do not include it in screenshots or show the source settings on stream.

## 3. Record a short test before going live

1. In Cohost, click **Start cohost**. Ask it a short question. In OBS, look for the avatar moving, captions appearing, and the **AG2 Cohost** meter moving in the **Audio Mixer** when it replies.
2. In OBS, click **Start Recording**, speak to the cohost, then click **Stop Recording**. Play back the recording and confirm you can hear both voices clearly, see the captions, and hear no echo. The OBS meter alone does not tell you what made it into the recording.
3. Click **Stop cohost** on the control page when you finish. To shut it down completely, press **Ctrl+C** in each startup terminal.

**Next time:** OBS saves the source and its position. When you restart the AI backend, copy the new overlay URL and replace the old one in **AG2 Cohost → Properties**. For no sound, duplicate sound, or help hearing the cohost through OBS, see the [OBS audio guide](usage.md#hear-it-and-send-it-to-the-stream) and [troubleshooting](troubleshooting.md).
