#!/bin/sh
# Packs the program into one file that Debian, Ubuntu and Linux Mint can install
set -e                       # stop at the first error
cd "$(dirname "$0")/.."      # go to the gpu_monitor folder, no matter where the script is started

version=$(sed -n 's/^VERSION = "\(.*\)".*/\1/p' version.py)
box=build/gpu-monitor

# 0. every function has to write into the log, and every function that Qt calls has to handle its own errors
/usr/bin/python3 packaging/check_log_coverage.py
/usr/bin/python3 packaging/check_error_handling.py

# 1. an empty box
rm -rf build
mkdir -p "$box/DEBIAN" "$box/usr/share/gpu-monitor"

# 2. every file goes to the place where it should be after the installation
sed "s/^Version:.*/Version: $version/" packaging/control > "$box/DEBIAN/control"
cp -r main.py crash_report.py version.py data_models error_handling gpu_reading log_keeping third_party updating \
    user_interface "$box/usr/share/gpu-monitor/"
install -D packaging/gpu-monitor "$box/usr/bin/gpu-monitor"
install -D packaging/gpu-monitor-update "$box/usr/libexec/gpu-monitor-update"
install -D packaging/gpu-monitor.policy "$box/usr/share/polkit-1/actions/io.github.aryan68125.gpu-monitor.policy"
install -D packaging/gpu-monitor.desktop "$box/usr/share/applications/gpu-monitor.desktop"
install -D packaging/gpu-monitor.svg "$box/usr/share/icons/hicolor/scalable/apps/gpu-monitor.svg"
install -D packaging/copyright "$box/usr/share/doc/gpu-monitor/copyright"

# 3. clean up, and set the rights: everybody may read, only the two scripts can be run
find "$box" -name __pycache__ -prune -exec rm -r {} +
find "$box" -type d -exec chmod 755 {} +
find "$box" -type f -exec chmod 644 {} +
chmod 755 "$box/usr/bin/gpu-monitor" "$box/usr/libexec/gpu-monitor-update"

# 4. close the box
dpkg-deb --root-owner-group --build "$box" "build/gpu-monitor_${version}_all.deb"
