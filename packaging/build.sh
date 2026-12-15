#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
cache=$root/packaging/cache
stage=$root/packaging/stage
mkdir -p dist "$stage"
make_tree() {
  local platform=$1 dest=$2 site=$3
  mkdir -p "$dest" "$site"
  cp app.py wireless.py quest-cast.svg README.md "$dest"
  cp /usr/share/licenses/spdx/GPL-3.0-only.txt "$dest/LICENSE"
  cp "$cache/LICENSE.scrcpy" "$dest/"
  for wheel in "$cache"/*"$platform"*.whl; do unzip -oq "$wheel" -d "$site"; done
}
linux=$stage/AppDir
mkdir -p "$linux/python" "$linux/tools"
tar xzf "$cache/py.tar.gz" -C "$linux"
make_tree manylinux "$linux" "$linux/python/lib/python3.12/site-packages"
cp -a tools/scrcpy-linux-x86_64-v3.1 "$linux/tools/"
cat > "$linux/AppRun" <<'RUN'
#!/bin/sh
root=$(dirname "$(readlink -f "$0")")
exec "$root/python/bin/python3.12" "$root/app.py" "$@"
RUN
chmod +x "$linux/AppRun"
cat > "$linux/quest-cast.desktop" <<'ENTRY'
[Desktop Entry]
Type=Application
Name=Quest Cast
Exec=quest-cast
Icon=quest-cast
Categories=AudioVideo;Video;
ENTRY
ln -sf quest-cast.svg "$linux/.DirIcon"
rm -f "$stage/image.squashfs"
mksquashfs "$linux" "$stage/image.squashfs" -comp zstd -processors 3 -noappend -no-progress
cat "$cache/runtime" "$stage/image.squashfs" > dist/Quest-Cast-x86_64.AppImage
chmod +x dist/Quest-Cast-x86_64.AppImage
win=$stage/windows
mkdir -p "$win/tools" "$win/python"
unzip -oq "$cache/python.zip" -d "$win/python"
unzip -oq "$cache/win.zip" -d "$win/tools"
make_tree win_amd64 "$win" "$win/python/Lib/site-packages"
echo 'Lib/site-packages' >> "$win/python/python312._pth"
python3 packaging/uninstall_manifest.py
export NSISDIR="$cache/nsis/usr/share/nsis"
"$cache/nsis/usr/bin/makensis" -V2 "$root/packaging/windows.nsi"
