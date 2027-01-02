# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

import os
from threading import Thread

from PyQt6.QtCore import QObject, QUrl, pyqtSignal
from PyQt6.QtGui import QActionGroup, QDesktopServices
from PyQt6.QtWidgets import QDialog, QLabel, QMessageBox, QProgressBar, QVBoxLayout, QWidget

from data_models.release_data_model import Release
from error_handling.safety_net import show_error
from log_keeping.call_log import log_now, logged, step, warn
from updating.updater import RELEASE_PAGE, can_install, find_update, install_update
from version import VERSION


# Opens a page in the browser. Qt raises no error if that fails, it only answers False
@logged
def open_page(address : str):
    try:
        if not QDesktopServices.openUrl(QUrl(address)):
            raise OSError(f"no program has opened {address}")
    except Exception as e:
        show_error(e, "The page can't be opened")


# Does slow work in a second thread. Otherwise, the window would freeze while it waits
class BackgroundJob(QObject):
    finished = pyqtSignal(object)  # the result of the work, or the error

    @logged
    def __init__(self, work, when_finished):
        super().__init__()
        self.work = work
        self.finished.connect(when_finished)
        Thread(target=self.run, daemon=True).start()
        step("started a second thread")

    # This runs in the second thread. It must not touch the window, so it only sends a signal
    @logged
    def run(self):
        try:
            result = self.work()
        except Exception as e:
            warn(f"the work has failed: {e}")
            result = e
        self.finished.emit(result)
        step("sent the result to the window")


# Shows that the installation is running. It can't be closed, and while it is open, the window can't be closed either
class WaitingDialog(QDialog):
    @logged
    def __init__(self, window : QWidget, text : str):
        step(f"shows: {text}")
        super().__init__(window)
        self.setWindowTitle("GPU Monitor")
        self.setModal(True)
        bar = QProgressBar()
        bar.setObjectName("gpu")  # green, like the bar of the GPU usage
        bar.setRange(0, 0)  # from 0 to 0: a moving bar, because nobody knows how long it takes
        bar.setTextVisible(False)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(text))
        layout.addWidget(bar)

    # Qt calls this for the Esc key and for the close button
    @logged
    def reject(self):
        try:
            step("stays open, because the installation is still running")
        except Exception as e:
            show_error(e, "The waiting window has a problem")


# The entries of the menu "Updates", and everything that happens after a click on them
class Updates():
    @logged
    def __init__(self, window : QWidget):
        self.window = window
        self.release = None  # the new version, if we have found one
        self.entries = QActionGroup(window)  # a group can be switched off and on with one line
        self.check_entry = self.entries.addAction("&Check for Updates")
        self.check_entry.triggered.connect(lambda: self.check())  # see @logged in call_log.py
        self.install_entry = self.entries.addAction("")
        self.install_entry.triggered.connect(lambda: self.install())
        self.install_entry.setVisible(False)  # until there is a new version
        step("created the entries")

    # The entries are switched off until the last dialog is closed. A dialog blocks the window, but the global menu
    # is outside of the window. Without this, a second click there would start a second installation
    @logged
    def check(self):
        try:
            self.entries.setEnabled(False)
            self.job = BackgroundJob(find_update, self.show_answer)
        except Exception as e:
            self.entries.setEnabled(True)
            show_error(e, "GPU Monitor can't look for an update")

    @logged
    def show_answer(self, answer : Release | Exception | None):
        step(f"the answer is {answer}")
        wants_update = False
        try:
            if isinstance(answer, Exception):
                raise answer
            if answer is None:
                QMessageBox.information(self.window, "GPU Monitor", f"You have the newest version, {VERSION}.")
            else:
                self.release = answer
                self.install_entry.setText(f"&Update to Version {answer.version}…")
                self.install_entry.setVisible(True)
                wants_update = self.ask(f"Version {answer.version} is available. You have version {VERSION}.", "Update")
        except Exception as e:
            show_error(e, "GPU Monitor can't look for an update")
        finally:
            self.entries.setEnabled(True)  # in every case, otherwise the menu would stay grey
        if wants_update:
            self.install()

    @logged
    def install(self):
        try:
            if not can_install():
                open_page(RELEASE_PAGE)
                return
            self.entries.setEnabled(False)
            self.waiting = WaitingDialog(self.window, f"Installing version {self.release.version}…")
            self.job = BackgroundJob(lambda: install_update(self.release), self.finish)
            self.waiting.show()
        except Exception as e:
            self.entries.setEnabled(True)
            show_error(e, "The update can't be installed")

    @logged
    def finish(self, answer : bool | Exception):
        try:
            self.waiting.accept()  # closes it
            step(f"the answer is {answer}")
            if isinstance(answer, Exception):
                raise answer
            if answer:
                # this process is still the old version, and would find the same update again
                self.check_entry.setEnabled(False)
                self.install_entry.setText("&Restart Now")
                self.install_entry.triggered.disconnect()
                self.install_entry.triggered.connect(lambda: self.restart())
                text = f"Version {self.release.version} is installed. Restart GPU Monitor to use it."
                if self.ask(text, "Restart Now"):
                    self.restart()
        except Exception as e:
            show_error(e, "The update can't be installed")
        finally:
            self.entries.setEnabled(True)

    # A question with two buttons. True = the user wants it now
    @logged
    def ask(self, text : str, yes : str) -> bool:
        step(f"asked: {text}")
        question = QMessageBox(QMessageBox.Icon.Question, "GPU Monitor", text, parent=self.window)
        yes_button = question.addButton(yes, QMessageBox.ButtonRole.AcceptRole)
        question.addButton("Later", QMessageBox.ButtonRole.RejectRole)
        question.exec()
        return question.clickedButton() is yes_button

    # The new version takes the place of this process
    @logged
    def restart(self):
        try:
            log_now("the new version takes the place of this process")
            os.execv("/usr/bin/gpu-monitor", ["gpu-monitor"])
        except Exception as e:
            show_error(e, "GPU Monitor can't restart itself", "Close it, and start it again from your menu.")
