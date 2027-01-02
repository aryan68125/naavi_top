# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtGui import QTextOption
from PyQt6.QtWidgets import (QApplication, QDialog, QDialogButtonBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QStyle,
                             QTextEdit, QVBoxLayout, QWidget)

from data_models.error_data_model import ErrorReport
from log_keeping.call_log import log_error, logged, step
from user_interface.style import chosen_theme

WIDTH = 560  # of the dialog, in pixels
ERROR_WIDTH = 480  # of the text in the field with the exact error
HIGHEST_ERROR = 130  # a longer text gets a scroll bar


# The message for everybody is at the top. Below it is the section with the exact error, and inside of this section are
# the possible causes
class ErrorDialog(QDialog):
    @logged
    def __init__(self, report : ErrorReport, window : QWidget | None = None, more_button : str = ""):
        super().__init__(window)
        step(report.message)
        self.report = report
        self.setWindowTitle("GPU Monitor")
        # a screen reader reads this when the dialog opens
        self.setAccessibleName("GPU Monitor")
        self.setAccessibleDescription(report.message)
        if window is None:  # with a window, the dialog gets the colours of the window
            choice = QSettings("gpu-monitor", "settings").value("theme", "dark")
            self.setStyleSheet(chosen_theme(choice).style_sheet())

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 16)
        layout.setSpacing(16)
        layout.addLayout(self.create_message())
        layout.addWidget(self.create_section())
        layout.addWidget(self.create_buttons(more_button))
        self.setFixedSize(WIDTH, self.heightForWidth(WIDTH))

    @logged
    def create_message(self) -> QHBoxLayout:
        icon = QLabel()
        icon.setPixmap(self.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxWarning).pixmap(40, 40))
        row = QHBoxLayout()
        row.setSpacing(16)
        row.addWidget(icon, alignment=Qt.AlignmentFlag.AlignTop)
        row.addWidget(self.create_text(self.report.message, "message"), 1)  # 1 = takes all the free space
        return row

    @logged
    def create_section(self) -> QFrame:
        section = QFrame(self)
        section.setObjectName("error")
        layout = QVBoxLayout(section)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.addWidget(self.create_text("Exact error", "heading"))
        layout.addWidget(self.create_exact_error(section))
        layout.addSpacing(8)
        layout.addWidget(self.create_text("Possible causes", "small_heading"))
        causes = QGridLayout()
        causes.setColumnStretch(1, 1)
        for row, cause in enumerate(self.report.causes):
            causes.addWidget(self.create_text("•"), row, 0, Qt.AlignmentFlag.AlignTop)
            causes.addWidget(self.create_text(cause), row, 1)
        layout.addLayout(causes)
        return section

    # A text field and not a label: a label can't break a long path into two lines, and can't have a scroll bar
    @logged
    def create_exact_error(self, section : QFrame) -> QTextEdit:
        field = QTextEdit(section)
        field.setPlainText(f"{self.report.exact_error}\n{self.report.place}".strip())
        field.setAccessibleName("Exact error")
        field.setReadOnly(True)
        field.setTabChangesFocus(True)
        field.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        field.ensurePolished()  # now it has the font of the style sheet
        copy = field.document().clone()  # the field doesn't know its width yet, so we measure the text in a copy
        copy.setTextWidth(ERROR_WIDTH)
        field.setFixedHeight(min(round(copy.size().height()), HIGHEST_ERROR) + 10)
        return field

    @logged
    def create_buttons(self, more_button : str) -> QDialogButtonBox:
        buttons = QDialogButtonBox(self)
        self.copy_button = buttons.addButton("&Copy Details", QDialogButtonBox.ButtonRole.ActionRole)
        self.copy_button.clicked.connect(lambda: self.copy_details())
        if more_button:
            buttons.addButton(more_button, QDialogButtonBox.ButtonRole.AcceptRole)
        close = buttons.addButton("C&lose", QDialogButtonBox.ButtonRole.RejectRole)
        close.setDefault(True)
        close.setFocus()
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        return buttons

    @logged
    def copy_details(self):
        try:
            QApplication.clipboard().setText(self.report.as_text(with_details=True))
            self.copy_button.setText("Copied")
        except Exception as e:  # no second dialog on top of this one, the log is enough
            log_error(e)

    # PlainText, because an error can contain a "<", and Qt would take it for a web page.
    # The user can mark the text with the mouse, for example to copy a command into a terminal
    @logged
    def create_text(self, text : str, name : str = "") -> QLabel:
        label = QLabel(text)
        label.setObjectName(name)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        label.setWordWrap(True)
        return label
