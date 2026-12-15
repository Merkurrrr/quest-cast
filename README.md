# Quest Cast

## ADB + scrcpy 3.1

> [!WARNING]
> **Quest Cast is an unofficial third-party project.** Google, Genymobile and Meta do not publish this guide or the Quest Cast app. If you’re unsure about a third-party bundle on GitHub, download [Android SDK Platform-Tools from Google](https://developer.android.com/tools/releases/platform-tools) and [scrcpy from Genymobile](https://github.com/Genymobile/scrcpy/releases) directly.

**One download includes both tools.** These links go directly to Genymobile’s original archives. We picked version 3.1 for compatibility with the original Quest.

| Computer | Download ADB + scrcpy | Verify the archive |
| --- | --- | --- |
| Windows x64 | [Windows ZIP](https://github.com/Genymobile/scrcpy/releases/download/v3.1/scrcpy-win64-v3.1.zip) | [Windows SHA-256](https://github.com/Genymobile/scrcpy/blob/v3.1/doc/windows.md) |
| Linux x86-64 | [Linux tar.gz](https://github.com/Genymobile/scrcpy/releases/download/v3.1/scrcpy-linux-x86_64-v3.1.tar.gz) | [Linux SHA-256](https://github.com/Genymobile/scrcpy/blob/v3.1/doc/linux.md) |

### Start a USB cast

1. Extract the entire archive. Keep ADB, scrcpy and the supporting files together.
2. Enable Developer Mode on your Quest and connect it with a USB data cable.
3. Open PowerShell or a terminal inside the extracted folder. Run the first command for your system. Accept **Allow USB debugging** in the headset for your own computer.
4. Repeat the first command until your headset shows up as `device`. Then run the second command to mirror video.

**Windows PowerShell**

```powershell
.\adb.exe devices
.\scrcpy.exe --no-audio --no-control
```

**Linux**

```sh
./adb devices
ADB="$PWD/adb" ./scrcpy --no-audio --no-control
```

For the Quest Cast desktop app and its single-eye TV view, visit [Quest Cast downloads and setup](https://quest-cast.merkurrrr.com/).

## Run from source

Install Python 3, PyQt6, ADB and FFmpeg. Make sure ADB and FFmpeg are on your PATH. From the repository root, run `./run.sh` on Linux or `python app.py` on Windows.

For Wi-Fi casting, extract the matching scrcpy archive above into `tools/` so the executable is at `tools/scrcpy-linux-x86_64-v3.1/scrcpy` or `tools/scrcpy-win64-v3.1/scrcpy.exe`.

See the [casting guide](USAGE.md) for controls and demo mode, and [packaging notes](packaging/BUILD.md) for release builds.

## Packaging Quest Cast

The Linux AppImage uses the AppImage type 2 runtime, Python Build Standalone and PyQt6. The Windows installer uses NSIS, the Python embeddable distribution and PyQt6. Both include the platform's scrcpy 3.1 release. ADB and FFmpeg are supplied by the Linux system. Windows includes ADB and uses FFmpeg from PATH for USB preview.

Place the verified upstream archives and the x86-64 wheels in `packaging/cache` before running `bash packaging/build.sh`. The build script expects the Linux portable scrcpy folder extracted under `tools/` and an extracted NSIS Debian package under `packaging/cache/nsis/`.

Dependencies and upstream source

- [scrcpy 3.1](https://github.com/Genymobile/scrcpy/tree/v3.1)
- [Android platform tools source](https://android.googlesource.com/platform/packages/modules/adb/)
- [Python Build Standalone](https://github.com/astral-sh/python-build-standalone)
- [CPython](https://github.com/python/cpython)
- [PyQt6 6.8.1 source distribution](https://pypi.org/project/PyQt6/6.8.1/#files)
- [Qt 6.8.2 source](https://download.qt.io/archive/qt/6.8/6.8.2/single/)
- [FFmpeg source](https://ffmpeg.org/download.html#get-sources)
- [AppImage runtime](https://github.com/AppImage/type2-runtime)
- [NSIS](https://nsis.sourceforge.io/Download)
