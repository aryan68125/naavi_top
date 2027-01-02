# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

import os
import subprocess
import sys
from shutil import which

from data_models.error_data_model import ErrorReport
from error_handling.explanations import create_report
from log_keeping.call_log import log_now, logged, logged_routine, step

ERROR_WAS_SHOWN = 3  # the exit code for packaging/gpu-monitor, so it doesn't show the same error again

# Small programs that open a window with a text. Nearly every desktop has one of them: GNOME, Cinnamon and MATE bring
# zenity, Kubuntu brings kdialog, and xmessage comes with KDE Plasma and with the X server
WINDOW_PROGRAMS = (
    ("zenity", "--error", "--no-markup", "--width=560", "--title=GPU Monitor", "--text"),
    ("kdialog", "--title", "GPU Monitor", "--error"),
    ("xmessage", "-center", "-title", "GPU Monitor"),
)


# If somebody has closed the terminal, even print() raises an error
@logged_routine
def print_safely(text : str):
    try:
        print(text, file=sys.stderr)
    except OSError:
        pass


# The last way to show an error: without Qt, because Qt is the problem. This function waits until the window is closed
@logged
def show_without_qt(report : ErrorReport):
    print_safely(report.as_text())
    environment = {**os.environ, "QT_QPA_PLATFORM": ""}  # kdialog uses Qt too, and a wrong setting would stop it too
    for command in WINDOW_PROGRAMS:
        if which(command[0]) is None:
            continue
        step(f"shows the error with {command[0]}")
        try:
            process = subprocess.run([*command, report.as_text()], env=environment, stderr=subprocess.DEVNULL)
            if process.returncode >= 0:  # below 0 = it has crashed
                return
        except OSError as e:  # this one can't be started, so we try the next one
            step(f"it can't be started: {e}")


# Qt ends the whole program right after a fatal message, for example if it can't open a window. We are faster: we show
# the message, and leave without a crash
@logged
def leave_after_fatal_message(text : str):
    log_now(f"Qt can't go on: {text}")
    show_without_qt(create_report(f"Qt: {text}", "", "", "GPU Monitor has to close", ""))
    os._exit(ERROR_WAS_SHOWN)  # and not sys.exit(), because we are in the middle of a function of Qt
