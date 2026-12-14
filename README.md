# Packaging Quest Cast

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
