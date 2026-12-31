#!/bin/sh
# Packs the program into one file that Debian, Ubuntu and Linux Mint can install
set -e                       # stop at the first error
cd "$(dirname "$0")/.."      # go to the gpu_monitor folder, no matter where the script is started

version=$(sed -n 's/^Version: //p' packaging/control)
box=build/gpu-monitor

# 1. an empty box
rm -rf build
mkdir -p "$box/DEBIAN" "$box/usr/share/gpu-monitor"

# 2. every file goes to the place where it should be after the installation
cp packaging/control "$box/DEBIAN/"
cp -r main.py data_models gpu_reading third_party user_interface "$box/usr/share/gpu-monitor/"
install -D packaging/gpu-monitor "$box/usr/bin/gpu-monitor"
install -D packaging/gpu-monitor.desktop "$box/usr/share/applications/gpu-monitor.desktop"
install -D packaging/gpu-monitor.svg "$box/usr/share/icons/hicolor/scalable/apps/gpu-monitor.svg"
install -D packaging/copyright "$box/usr/share/doc/gpu-monitor/copyright"

# 3. clean up, and set the rights: everybody may read, only the start script can be run
find "$box" -name __pycache__ -prune -exec rm -r {} +
find "$box" -type d -exec chmod 755 {} +
find "$box" -type f -exec chmod 644 {} +
chmod 755 "$box/usr/bin/gpu-monitor"

# 4. close the box
dpkg-deb --root-owner-group --build "$box" "build/gpu-monitor_${version}_all.deb"
