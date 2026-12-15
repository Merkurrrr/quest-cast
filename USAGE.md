# Quest Cast

A local Linux window that mirrors video from a Quest using [Meta's ADB mirroring method](https://developers.meta.com/vr/documentation/native/android/mobile-adb-mirroring/). It uses the Android screen recorder and FFmpeg. It has no cloud service, login, room link, recording file or inbound network listener. It does not advertise a Google Cast device in the headset menu.

## Start

Run `./run.sh`. The app uses Python 3, PyQt6, ADB and FFmpeg on PATH.

1. Connect the headset by USB data cable, wake it, and approve USB debugging for this computer. Developer mode must already be enabled. An existing authorized wireless ADB connection also appears in the device list. Wi-Fi cast temporarily enables wireless debugging on the headset.
2. Select your headset and click **Start cast**. Only start sharing when you're ready for the PC to see the headset display.
3. USB and Wi-Fi both start in **Left · 16∶9**. Wi-Fi crops the Quest 1 display to a centered 1280 × 720 image. USB crops the decoded preview to the same proportions. Pick **Right · 16∶9** to change eyes or **Full view** to show both.
4. Press **F** or **F11** for fullscreen, **Esc** to return, and **Stop cast** to disconnect.

Headset capture is video-only. Some apps block capture. A short gap may occur when Android's 180-second screen recorder session renews. If the Quest goes to sleep, wake it and start again.

## Check without a headset

Run `./run.sh --demo` for a moving local test signal. Run `QT_QPA_PLATFORM=offscreen python3 -m unittest -v` in this directory to test device discovery, framing, cropping and the live decoder. Demo mode requires FFmpeg with libx264.

## Wi-Fi cast

1. Use a trusted private network shared by the Quest 1 and this PC. Select the authorized USB headset and the desired eye crop. Stop any USB cast first.
2. Click **Wi-Fi cast**. Accept the network debugging notice and allow the connection inside the headset. Keep USB connected until the separate **Quest Cast | Wi-Fi** window shows video.
3. Unplug the cable. To finish, close the scrcpy window. When the app enabled network debugging, it requests USB mode again. If the connection drops before cleanup, restart the headset to disable the temporary ADB listener.

Wireless mode uses a portable, checksum-verified [scrcpy 3.1](https://github.com/Genymobile/scrcpy/releases/tag/v3.1) in `tools/scrcpy-linux-x86_64-v3.1` and the system ADB. Version 5.1 connected but reported zero frames on the tested Quest 1. Choose **Wi-Fi 60 FPS** (default, 1280 px maximum edge and 10 Mbps) or **Wi-Fi 30 FPS** (1600 px and 6 Mbps) before starting. Try the left or right 16∶9 crop to reduce encoder work. The main window shows scrcpy's reported FPS and skipped frames. A cap cannot guarantee the headset will produce that many frames. The original Quest measured 27–31 FPS in a short cropped test at the 30 FPS setting. The 60 FPS target still needs a headset test. The game and wired viewer keep their own rates.
