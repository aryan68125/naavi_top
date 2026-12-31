# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from PyQt6.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget


# One line: a title on the left, a number on the right
class Headline(QWidget):
    def __init__(self, title : str):
        super().__init__()
        self.value = QLabel()
        self.value.setObjectName("value")  # QLabel#value in the style sheet
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel(title))
        layout.addStretch()  # empty space that pushes the number to the right
        layout.addWidget(self.value)

    def show_value(self, text : str):
        self.value.setText(text)


# A headline with a bar below it. The name decides about the colour: "gpu" is green, "vram" is yellow
class UsageBar(QWidget):
    def __init__(self, title : str, name : str):
        super().__init__()
        self.headline = Headline(title)
        self.bar = QProgressBar()
        self.bar.setObjectName(name)  # QProgressBar#gpu or QProgressBar#vram in the style sheet
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)  # the headline already shows the number
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.headline)
        layout.addWidget(self.bar)

    def show_usage(self, percent : int, text : str):
        self.headline.show_value(text)
        self.bar.setValue(percent)
