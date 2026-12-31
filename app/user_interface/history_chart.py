# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QWidget

from user_interface.style import DARK

SECONDS_TO_SHOW = 120

LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter


# Two lines that show the last two minutes: the GPU usage and the VRAM usage
class HistoryChart(QWidget):
    def __init__(self):
        super().__init__()
        self.theme = DARK
        self.history = []
        self.mouse_x = None  # None = the mouse is not on the chart
        self.setMouseTracking(True)  # without this, Qt only reports the mouse while a button is pressed
        self.setFixedHeight(180)

    # One pair per second: (GPU percent, VRAM percent). The newest pair is at the end
    def show_history(self, history):
        self.history = history
        self.update()

    # The place of the two lines. The space around it is for the text
    def chart_area(self) -> QRectF:
        return QRectF(44, 34, self.width() - 50, self.height() - 60)

    # From a measurement to a place in the window. age = how many seconds ago, 0 = now
    def point(self, age : int, percent : int) -> QPointF:
        area = self.chart_area()
        return QPointF(area.right() - area.width() * age / SECONDS_TO_SHOW,
                       area.bottom() - area.height() * percent / 100)

    # The other way round: which second is under the mouse?
    def selected_age(self) -> int:
        if self.mouse_x is None:
            return 0
        area = self.chart_area()
        age = round((area.right() - self.mouse_x) * SECONDS_TO_SHOW / area.width())
        return min(max(age, 0), len(self.history) - 1)  # never outside of the history

    def paintEvent(self, event):
        if not self.history:  # nothing was measured yet
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.draw_background(painter)
        gpu_percents = [gpu for gpu, _ in self.history]
        vram_percents = [vram for _, vram in self.history]
        self.draw_line(painter, "GPU", self.theme.gpu, gpu_percents, text_x=self.width() - 210)
        self.draw_line(painter, "VRAM", self.theme.vram, vram_percents, text_x=self.width() - 100)

    # The thin lines, the percentages on the left and the time
    def draw_background(self, painter : QPainter):
        area = self.chart_area()
        painter.setPen(QColor(self.theme.line))
        for percent in (0, 50, 100):
            painter.drawLine(self.point(SECONDS_TO_SHOW, percent), self.point(0, percent))
        age = self.selected_age()
        if self.mouse_x is not None:
            painter.drawLine(self.point(age, 0), self.point(age, 100))
        painter.setPen(QColor(self.theme.small_text))
        for percent in (0, 50, 100):
            painter.drawText(QRectF(0, self.point(0, percent).y() - 10, 38, 20), RIGHT, f"{percent}%")
        below = QRectF(area.left(), area.bottom() + 6, area.width(), 20)
        painter.drawText(below, LEFT, f"{SECONDS_TO_SHOW} s ago")
        painter.drawText(below, RIGHT, "now")
        painter.setPen(QColor(self.theme.text))
        painter.drawText(QRectF(0, 0, 200, 20), LEFT, "History" if self.mouse_x is None else f"{age} s ago")

    # One line of the chart, a dot on the selected second, and its number at the top. text_x = where the text starts
    def draw_line(self, painter : QPainter, name : str, color : str, percents : list[int], text_x : int):
        newest = len(percents) - 1
        points = [self.point(newest - number, percent) for number, percent in enumerate(percents)]
        painter.setPen(QPen(QColor(color), 2))  # 2 pixels wide
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolyline(QPolygonF(points))
        painter.drawLine(QPointF(text_x, 10), QPointF(text_x + 14, 10))

        selected = newest - self.selected_age()
        painter.setPen(QPen(QColor(self.theme.background), 2))  # a thin ring, so the dot stands out from the line
        painter.setBrush(QColor(color))
        painter.drawEllipse(points[selected], 5, 5)
        painter.setPen(QColor(self.theme.text))
        painter.drawText(QRectF(text_x + 20, 0, 90, 20), LEFT, f"{name} {percents[selected]}%")

    def mouseMoveEvent(self, event):
        self.mouse_x = event.position().x()
        self.update()

    def leaveEvent(self, event):
        self.mouse_x = None
        self.update()
