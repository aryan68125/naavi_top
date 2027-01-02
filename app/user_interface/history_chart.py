# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QWidget

from error_handling.safety_net import show_routine_error
from log_keeping.call_log import logged, logged_routine, step
from user_interface.style import DARK, is_hot

SECONDS_TO_SHOW = 120
NAME_COLUMNS = (482, 365, 165)  # where the names at the top start, in pixels from the right side

LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter


# Five lines that show the last two minutes: the usage and the clock of GPU and VRAM, and the GPU temperature.
# They share the scale from 0 to 100, so the real numbers with their units are at the top
class HistoryChart(QWidget):
    # The highest clock is the 100 on the scale, like in the bars. 0 = the driver could not tell us
    @logged
    def __init__(self, max_gpu_clock : int, max_vram_clock : int):
        super().__init__()
        step(f"the highest clocks are {max_gpu_clock} and {max_vram_clock} MHz")
        self.max_gpu_clock = max_gpu_clock
        self.max_vram_clock = max_vram_clock
        self.theme = DARK
        self.history = []
        self.mouse_x = None  # None = the mouse is not on the chart
        self.setMouseTracking(True)  # without this, Qt only reports the mouse while a button is pressed
        self.setFixedHeight(200)

    # One group per second: (GPU percent, VRAM percent, GPU clock, VRAM clock, temperature). The newest is at the end
    @logged_routine
    def show_history(self, history):
        step("took the new history")
        self.history = history
        self.update()

    # The place of the lines. The space around it is for the text
    @logged_routine
    def chart_area(self) -> QRectF:
        return QRectF(44, 54, self.width() - 50, self.height() - 80)

    # From a number on the scale to a place in the window. age = how many seconds ago, 0 = now
    @logged_routine
    def point(self, age : int, value : float) -> QPointF:
        area = self.chart_area()
        return QPointF(area.right() - area.width() * age / SECONDS_TO_SHOW,
                       area.bottom() - area.height() * value / 100)

    # The other way round: which second is under the mouse?
    @logged_routine
    def selected_age(self) -> int:
        if self.mouse_x is None:
            return 0
        area = self.chart_area()
        age = round((area.right() - self.mouse_x) * SECONDS_TO_SHOW / area.width())
        return min(max(age, 0), len(self.history) - 1)  # never outside of the history

    @logged_routine
    def paintEvent(self, event):
        if not self.history:  # nothing was measured yet
            step("there is no history yet")
            return
        try:
            with QPainter(self) as painter:  # "with" also closes the painter after an error. An open one can crash Qt
                self.draw(painter)
        except Exception as e:
            show_routine_error(e, "The history can't be drawn")

    @logged_routine
    def draw(self, painter : QPainter):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.draw_background(painter)
        theme = self.theme
        gpu_percents, vram_percents, gpu_clocks, vram_clocks, temperatures = zip(*self.history)
        self.draw_line(painter, 0, "GPU", "%", theme.gpu, gpu_percents)
        self.draw_line(painter, 1, "VRAM", "%", theme.vram, vram_percents)
        self.draw_line(painter, 2, "GPU clock", " MHz", theme.gpu_clock, gpu_clocks, highest=self.max_gpu_clock)
        # A busy GPU has 100% usage and the highest VRAM clock at the same time, and one line would hide the other.
        # With 0.95, the line of the VRAM clock is a little above the 100, so we can see both
        self.draw_line(painter, 3, "VRAM clock", " MHz", theme.vram_clock, vram_clocks,
                       highest=0.95 * self.max_vram_clock)
        self.draw_line(painter, 4, "Temperature", " °C", theme.temperature, temperatures, is_red=is_hot)

    # The thin lines, the numbers on the left and the time
    @logged_routine
    def draw_background(self, painter : QPainter):
        area = self.chart_area()
        painter.setPen(QColor(self.theme.line))
        for value in (0, 50, 100):
            painter.drawLine(self.point(SECONDS_TO_SHOW, value), self.point(0, value))
        age = self.selected_age()
        if self.mouse_x is not None:
            painter.drawLine(self.point(age, 0), self.point(age, 100))
        painter.setPen(QColor(self.theme.small_text))
        for value in (0, 50, 100):
            painter.drawText(QRectF(0, self.point(0, value).y() - 10, 38, 20), RIGHT, str(value))
        below = QRectF(area.left(), area.bottom() + 6, area.width(), 20)
        painter.drawText(below, LEFT, f"{SECONDS_TO_SHOW} s ago")
        painter.drawText(below, RIGHT, "now")
        painter.setPen(QColor(self.theme.text))
        painter.drawText(QRectF(0, 0, 200, 20), LEFT, "History" if self.mouse_x is None else f"{age} s ago")

    # One line of the chart, a dot on the selected second, and its number at the top.
    # place = where the name is: 0 and 1 are the first column, 2 and 3 the second, 4 is the third.
    # highest = the value that is the 100 on the scale.
    # is_red = a question that we ask for every value: does it have to be red?
    @logged_routine
    def draw_line(self, painter : QPainter, place : int, name : str, unit : str, color : str,
                  values : list[int | None], highest : float = 100, is_red=lambda value: False):
        newest = len(values) - 1
        # every second has its own colour, so only the hot part of the line is red. Qt mixes the colours in between
        colors = [QColor(self.theme.hot if is_red(value) else color) for value in values]
        line_colors = QLinearGradient(self.point(newest, 0), self.point(0, 0))
        for number, second_color in enumerate(colors):
            line_colors.setColorAt(number / max(newest, 1), second_color)
        # None = there was no measurement in this second, or we don't know the highest value.
        # An overclocked GPU can be faster than its highest clock, but the line has to stay below the names
        heights = [min(100 * value / highest, 106) if value is not None and highest else None for value in values]
        points = [self.point(newest - number, height) for number, height in enumerate(heights) if height is not None]
        painter.setPen(QPen(QBrush(line_colors), 2))  # 2 pixels wide
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolyline(QPolygonF(points))

        selected = newest - self.selected_age()
        value, height = values[selected], heights[selected]
        column, row = divmod(place, 2)
        text_x, text_y = self.width() - NAME_COLUMNS[column], 20 * row
        painter.setPen(QPen(colors[selected], 2))
        painter.drawLine(QPointF(text_x, text_y + 10), QPointF(text_x + 14, text_y + 10))
        if height is not None:
            painter.setPen(QPen(QColor(self.theme.background), 2))  # a thin ring, so the dot stands out from the line
            painter.setBrush(colors[selected])
            painter.drawEllipse(self.point(newest - selected, height), 5, 5)
        painter.setPen(QColor(self.theme.hot if is_red(value) else self.theme.text))
        text = "?" if value is None else f"{value:,}{unit}"
        painter.drawText(QRectF(text_x + 20, text_y, 180, 20), LEFT, f"{name} {text}")

    @logged_routine
    def mouseMoveEvent(self, event):
        try:
            step("another second was selected")
            self.mouse_x = event.position().x()
            self.update()
        except Exception as e:
            show_routine_error(e, "The history can't follow the mouse")

    @logged_routine
    def leaveEvent(self, event):
        try:
            step("the mouse has left the chart")
            self.mouse_x = None
            self.update()
        except Exception as e:
            show_routine_error(e, "The history can't follow the mouse")
