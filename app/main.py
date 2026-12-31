# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

import signal
import sys

from PyQt6.QtWidgets import QApplication, QMessageBox

from gpu_reading.gpu_reader import GpuError, GpuReader
from user_interface.monitor_window import MonitorWindow


def main() -> int:
    signal.signal(signal.SIGINT, signal.SIG_DFL)  # Ctrl+C in the terminal closes the program
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # looks the same on every desktop
    app.setDesktopFileName("gpu-monitor")  # connects the window with its entry and icon in the start menu
    try:
        window = MonitorWindow(GpuReader())
    except GpuError as e:
        QMessageBox.critical(None, "GPU Monitor", f"No NVIDIA GPU can be used on this computer: {e}")
        return 1
    window.show()
    return app.exec()  # runs until the window is closed


if __name__ == "__main__":
    sys.exit(main())
