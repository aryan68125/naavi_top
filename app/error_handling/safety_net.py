# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

import sys
import threading
from time import monotonic

from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtWidgets import QApplication

from data_models.error_data_model import ErrorReport
from error_handling.explanations import explain
from error_handling.without_qt import print_safely, show_without_qt
from log_keeping.call_log import log_error, logged, logged_routine, step
from user_interface.error_dialog import ErrorDialog

SECONDS_OF_SILENCE = 60  # an error that comes back every second is only shown again after it was gone for so long


# Collects the errors and shows them, one dialog after the other
class ErrorDesk(QObject):
    arrived = pyqtSignal(ErrorReport)

    @logged
    def __init__(self):
        super().__init__()
        self.window = None  # the dialogs belong to it, as soon as there is one
        self.dialog = None  # the one that is open right now
        self.waiting = []  # the reports that come after it
        self.last_time = {}  # {the message or the place of an error: when it was reported last}
        # Queued = not now, but as soon as Qt has nothing else to do, and always in the first thread. An error can come
        # from a second thread or from the middle of a drawing, and a dialog must not be opened there
        self.arrived.connect(self.take, Qt.ConnectionType.QueuedConnection)

    # Did we have the same message, or an error at the same place in the code, a moment ago?
    @logged_routine
    def is_known(self, report : ErrorReport) -> bool:
        now = monotonic()
        keys = [key for key in (report.message, report.place) if key]
        last_time = max(self.last_time.get(key, -SECONDS_OF_SILENCE) for key in keys)
        self.last_time.update(dict.fromkeys(keys, now))
        return now - last_time < SECONDS_OF_SILENCE

    @logged
    def take(self, report : ErrorReport):
        try:
            self.waiting.append(report)
            self.show_next()
        except Exception as e:
            self.show_all_without_qt(e)

    @logged
    def show_next(self):
        if self.dialog or not self.waiting:
            return
        step(self.waiting[0].message)
        self.dialog = ErrorDialog(self.waiting[0], self.window)
        self.dialog.finished.connect(lambda: self.close_dialog())
        self.dialog.open()  # and not exec(), which would stop the window behind it
        del self.waiting[0]

    @logged
    def close_dialog(self):
        try:
            self.dialog.deleteLater()
            self.dialog = None
            self.show_next()
        except Exception as e:
            self.show_all_without_qt(e)

    # Not even the dialog works
    @logged
    def show_all_without_qt(self, error : Exception):
        log_error(error)
        self.dialog = None
        while self.waiting:
            show_without_qt(self.waiting.pop(0))


desk = ErrorDesk()


# For the "except" in our functions. It can be called from everywhere, also from a second thread.
# what = the first half of the message, for example "The page can't be opened"
def show_error(error : Exception, what : str, what_now : str = "", is_routine : bool = False):
    try:
        log_error(error)
        report = explain(error, what, what_now)
        if desk.is_known(report) and is_routine:
            step("the user knows this error already")
            return
        desk.arrived.emit(report)
    except Exception as e:  # an error while we report an error
        print_safely(f"GPU Monitor can't show an error: {e!r}. The error was: {error!r}")


# For everything that happens by itself and not after a click. If it fails every second, there is still only one dialog
def show_routine_error(error : Exception, what : str, what_now : str = "The rest of GPU Monitor goes on."):
    show_error(error, what, what_now, is_routine=True)


# The program can't go on. This function waits until the user has closed the dialog
def show_last_error(error : Exception, what : str):
    log_error(error)
    report = explain(error, what, "GPU Monitor closes now.")
    try:
        app = QApplication.instance() or QApplication(sys.argv)
        ErrorDialog(report).exec()
    except Exception as e:
        log_error(e)
        show_without_qt(report)


# Python calls this for every error that no "except" has caught. Without it, PyQt stops the whole program
@logged
def catch_lost_error(error : BaseException):
    if isinstance(error, Exception):
        show_routine_error(error, "A part of GPU Monitor has a problem")


@logged
def catch_lost_errors():
    sys.excepthook = lambda kind, error, way: catch_lost_error(error)
    threading.excepthook = lambda lost: catch_lost_error(lost.exc_value)
    sys.unraisablehook = lambda lost: catch_lost_error(lost.exc_value)
