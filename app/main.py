# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

import os
import signal
import sys
from platform import python_version

from error_handling.explanations import explain
from error_handling.without_qt import ERROR_WAS_SHOWN, show_without_qt

# Without PyQt6, there is no window and no log, but there is still a message
try:
    from PyQt6.QtCore import QT_VERSION_STR
    from PyQt6.QtWidgets import QApplication

    from error_handling.safety_net import catch_lost_errors, desk, show_last_error
    from gpu_reading.gpu_reader import GpuReader
    from log_keeping.call_log import log_now, logged
    from log_keeping.log_files import start_logging
    from user_interface.monitor_window import MonitorWindow
    from version import VERSION
except Exception as e:
    show_without_qt(explain(e, "GPU Monitor can't start"))
    sys.exit(ERROR_WAS_SHOWN)


@logged
def main() -> int:
    try:
        catch_lost_errors()
        start_logging()
        log_now(f"GPU Monitor {VERSION} starts, with Python {python_version()} and Qt {QT_VERSION_STR}")
        signal.signal(signal.SIGINT, signal.SIG_DFL)  # Ctrl+C in the terminal closes the program
        app = QApplication(sys.argv)
        app.setStyle("Fusion")  # looks the same on every desktop
        app.setDesktopFileName("gpu-monitor")  # connects the window with its entry and icon in the start menu
        desk.window = MonitorWindow(GpuReader())
        desk.window.show()
        return app.exec()  # runs until the window is closed
    except Exception as e:
        show_last_error(e, "GPU Monitor can't start")
        return ERROR_WAS_SHOWN


if __name__ == "__main__":
    # and not sys.exit(main()): Python would now destroy the parts of the window in any order, and Qt can crash there
    os._exit(main())
