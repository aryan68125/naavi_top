# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtWidgets import QHeaderView, QTableWidget, QTableWidgetItem

from data_models.gpu_data_model import GpuProgram
from error_handling.safety_net import show_routine_error
from log_keeping.call_log import logged, logged_routine
from user_interface.style import memory_text

COLUMNS = ["Program", "Type", "PID", "GPU", "VRAM"]
NUMBER_COLUMNS = ["PID", "GPU", "VRAM"]


# The list of programs that use the GPU
class ProgramTable(QTableWidget):
    @logged
    def __init__(self):
        super().__init__(0, len(COLUMNS))  # 0 rows for now
        for column, title in enumerate(COLUMNS):
            self.setHorizontalHeaderItem(column, self.field(title, column))
        # the first column gets all the free space, because program names are long
        self.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.verticalHeader().hide()
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setMinimumHeight(150)
        # the table is only for reading: no typing and no marked rows
        self.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    # Qt asks: how big do you want to be? We answer with the smallest height, so in a low window the table shrinks
    # before the whole window needs a scroll bar. In a high window, the table still gets all the free space
    @logged_routine
    def sizeHint(self) -> QSize:
        try:
            return QSize(super().sizeHint().width(), self.minimumHeight())
        except Exception as e:
            show_routine_error(e, "The list of programs can't tell its size")
            return super().sizeHint()

    @logged_routine
    def show_programs(self, programs : list[GpuProgram]):
        self.setRowCount(len(programs))
        for row, program in enumerate(programs):
            texts = [program.name, program.kind, str(program.pid),
                     f"{program.gpu_percent}%", memory_text(program.vram)]
            for column, text in enumerate(texts):
                self.setItem(row, column, self.field(text, column))

    # One field of the table. Numbers are easier to compare when they end at the same place
    @logged_routine
    def field(self, text : str, column : int) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        side = Qt.AlignmentFlag.AlignRight if COLUMNS[column] in NUMBER_COLUMNS else Qt.AlignmentFlag.AlignLeft
        item.setTextAlignment(side | Qt.AlignmentFlag.AlignVCenter)
        return item
