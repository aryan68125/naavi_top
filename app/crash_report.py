# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

# packaging/gpu-monitor starts this file if GPU Monitor has crashed. If this file fails too, it has its own window
import os
import re
import sys
from datetime import date
from signal import Signals, strsignal

from PyQt6.QtWidgets import QApplication

from data_models.error_data_model import ErrorReport
from error_handling.explanations import create_report
from error_handling.without_qt import show_without_qt
from log_keeping.call_log import log_error, logged, step, warn
from log_keeping.log_files import APP_FOLDER, find_log_folder, start_logging
from log_keeping.log_table import LOG_NAME
from user_interface.error_dialog import ErrorDialog

PLEASE_RESTART = 10  # the exit code for packaging/gpu-monitor


# In a crash, Python can only write down where it was (see faulthandler in log_files.py). "" = there is nothing
@logged
def read_last_words() -> str:
    try:
        log = find_log_folder(APP_FOLDER) / date.today().strftime(LOG_NAME)
        last_run = log.read_text(errors="replace").rpartition(" starts, with Python ")[2]
        return last_run.partition("Fatal Python error: ")[2]
    except OSError as e:
        log_error(e)
        return ""


@logged
def explain_crash(exit_code : int) -> ErrorReport:
    number = exit_code - 128  # the shell adds 128 if a signal has ended the program
    exact_error = f"Crash: {strsignal(number)} ({Signals(number).name})" if number > 0 else f"Exit code {exit_code}"
    last_words = read_last_words()
    way = re.findall(r'File ".*/(.+)", line (\d+) in (\S+)', last_words.partition("Current thread")[2])
    places = [f"{file}, line {line}, in {function}" for file, line, function in way if file != "call_log.py"]
    warn(exact_error)
    return create_report(exact_error, places[0] if places else "", last_words,
                         "GPU Monitor closed unexpectedly", "You can start it again.")


@logged
def main() -> int:
    start_logging()
    report = explain_crash(int(sys.argv[1]))
    try:
        app = QApplication(sys.argv)
        app.setStyle("Fusion")
        app.setDesktopFileName("gpu-monitor")
        return PLEASE_RESTART if ErrorDialog(report, more_button="&Restart GPU Monitor").exec() else 0
    except Exception as e:
        log_error(e)
        show_without_qt(report)
        return 0


if __name__ == "__main__":
    os._exit(main())  # the same as in main.py
