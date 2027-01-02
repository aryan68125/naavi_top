# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

import atexit
import faulthandler
import logging
import os
import sqlite3
import sys
from collections import deque
from datetime import date
from logging.handlers import WatchedFileHandler
from pathlib import Path

from PyQt6.QtCore import QtMsgType, qInstallMessageHandler

from error_handling.safety_net import show_error
from error_handling.without_qt import leave_after_fatal_message, print_safely
from log_keeping.call_log import LOG, logged, logged_routine, step, warn
from log_keeping.log_table import LOG_NAME, TABLE_NAME, update_log_table

APP_FOLDER = Path(__file__).resolve().parent.parent


# From git: app/logs. But an installed program is in /usr, and only the administrator can write there.
# For this case, Linux has a folder for the logs of every user
def find_log_folder(app_folder : Path) -> Path:
    if not app_folder.is_relative_to("/usr"):
        return app_folder / "logs"
    state_folder = Path(os.environ.get("XDG_STATE_HOME", ""))
    if not state_folder.is_absolute():
        state_folder = Path.home() / ".local/state"
    return state_folder / "gpu-monitor/logs"


# The details of an error have many lines. They move to the right, so only a real entry starts with "["
class LogFormatter(logging.Formatter):
    def formatException(self, error) -> str:
        return "    " + super().formatException(error).replace("\n", "\n    ")


# Writes into the file of the current day. WatchedFileHandler looks at the name before every line, and opens the file
# again if the name leads to another file. So a new name after midnight is enough
class DailyLogFile(WatchedFileHandler):
    def __init__(self, folder : Path):
        self.folder = folder
        self.day = None
        self.crash_file = None
        self.has_failed = False
        super().__init__(folder / date.today().strftime(LOG_NAME), encoding="utf-8")
        self.setFormatter(LogFormatter("[%(asctime)s][%(levelname)s] %(message)s", "%H:%M:%S][%Y-%m-%d"))

    def emit(self, record):
        day = date.fromtimestamp(record.created)
        self.baseFilename = str(self.folder / day.strftime(LOG_NAME))
        try:
            super().emit(record)
            if day != self.day:
                self.day = day  # before the next line, because start_day() writes into the log too
                self.start_day()
        except Exception:
            self.handleError(record)

    def start_day(self):
        # If Qt or the driver crashes, no Python code can run any more. This still writes the last calls into the file
        old_file, self.crash_file = self.crash_file, open(self.baseFilename, "a")
        faulthandler.enable(self.crash_file)
        if old_file:
            old_file.close()
        clean_up(self.folder, self.day)

    # For example, the disk is full. The program is more important than its log, so it goes on. One message is enough
    def handleError(self, record):
        if not self.has_failed:
            self.has_failed = True
            show_error(sys.exc_info()[1], "GPU Monitor can't write its log", "It goes on without the log.")


# Runs at every start and after midnight. A problem with the table must not stop the program
@logged
def clean_up(folder : Path, today : date):
    try:
        deleted = update_log_table(folder, today)
    except (sqlite3.OperationalError, OSError) as e:  # for example: another GPU Monitor is writing into it right now
        show_error(e, "GPU Monitor can't delete its old log files", "It tries it again at the next start.")
        return
    except sqlite3.DatabaseError as e:  # the file is damaged. The folder knows everything, so we create a new one
        warn(f"the table of the log files was damaged and is new now: {e}")
        (folder / TABLE_NAME).unlink()
        deleted = update_log_table(folder, today)
    step(f"deleted {', '.join(deleted) or 'nothing'}")


last_qt_messages = deque(maxlen=4)  # the reason for a fatal message is often in the messages before it


# Qt has its own messages, for example about a mistake in a style sheet
@logged_routine
def log_qt_message(kind : QtMsgType, place, text : str):
    last_qt_messages.append(text.strip())
    if kind == QtMsgType.QtFatalMsg:
        leave_after_fatal_message("\n".join(last_qt_messages))
    warn(f"Qt says: {text}")
    print_safely(text)  # like without our log


# After this, everything is written into the file. Without it, only warnings and errors appear in the terminal
def start_logging():
    try:
        folder = find_log_folder(APP_FOLDER)
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        LOG.addHandler(DailyLogFile(folder))
    except Exception as e:  # a program without a log is better than no program
        show_error(e, "GPU Monitor can't write its log", "It goes on without the log.")
    LOG.setLevel(logging.DEBUG)
    qInstallMessageHandler(log_qt_message)
    atexit.register(qInstallMessageHandler, None)  # Qt can still have messages when Python has already ended
