# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from PyQt6.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget

from log_keeping.call_log import logged, logged_routine, step


# One line: a title on the left, a number on the right
class Headline(QWidget):
    @logged
    def __init__(self, title : str):
        super().__init__()
        step(title)
        self.value = QLabel()
        self.value.setObjectName("value")  # QLabel#value in the style sheet
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel(title))
        layout.addStretch()  # empty space that pushes the number to the right
        layout.addWidget(self.value)

    # hot = True: the number is red
    @logged_routine
    def show_value(self, text : str, hot : bool = False):
        if self.value.property("hot") != hot:
            self.value.setProperty("hot", hot)  # QLabel#value[hot="true"] in the style sheet
            self.value.style().polish(self.value)  # Qt only looks at the style sheet again when we ask for it
        self.value.setText(text)
        step("showed a value")


# A headline with a bar below it. The name decides about the colour: "gpu" is green, "gpu_clock" is purple and so on
class UsageBar(QWidget):
    @logged
    def __init__(self, title : str, name : str):
        super().__init__()
        self.headline = Headline(title)
        self.bar = QProgressBar()
        self.bar.setObjectName(name)  # for example QProgressBar#gpu in the style sheet
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)  # the headline already shows the number
        size_policy = self.bar.sizePolicy()
        size_policy.setRetainSizeWhenHidden(True)  # an invisible bar keeps its place, so nothing jumps
        self.bar.setSizePolicy(size_policy)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.headline)
        layout.addWidget(self.bar)

    # percent = None: we don't know what 100% would be, so there is no bar
    @logged_routine
    def show_usage(self, percent : int | None, text : str):
        self.headline.show_value(text)
        self.bar.setVisible(percent is not None)
        self.bar.setValue(min(percent or 0, 100))  # the power can be above its limit for a moment
