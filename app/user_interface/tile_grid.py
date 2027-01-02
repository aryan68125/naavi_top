# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from PyQt6.QtCore import QEvent, QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QToolTip, QWidget

from error_handling.safety_net import show_routine_error
from log_keeping.call_log import logged, logged_routine, step
from user_interface.style import DARK

TILE_HEIGHT = 28
GAP = 3  # empty space between two tiles, in pixels


# Green squares like the activity picture on GitHub, with a percentage in every square
class TileGrid(QWidget):
    @logged
    def __init__(self, columns : int):
        super().__init__()
        step(f"{columns} columns")
        self.theme = DARK
        self.columns = columns
        self.tiles = []

    # Every tile is a pair: (percent, text that appears when the mouse is on the tile)
    @logged_routine
    def show_tiles(self, tiles : list[tuple[int, str]]):
        step("took the new tiles")
        self.tiles = tiles
        rows = (len(tiles) + self.columns - 1) // self.columns  # rounded up
        self.setFixedHeight(rows * (TILE_HEIGHT + GAP))
        self.update()  # tells Qt: please call paintEvent again

    # The place of tile number 0, 1, 2, ... The tiles always fill the whole width of the window
    @logged_routine
    def tile_area(self, number : int) -> QRectF:
        row, column = divmod(number, self.columns)
        step = (self.width() + GAP) / self.columns
        return QRectF(column * step, row * (TILE_HEIGHT + GAP), step - GAP, TILE_HEIGHT)

    # Qt calls this method when the tiles have to be drawn
    @logged_routine
    def paintEvent(self, event):
        try:
            with QPainter(self) as painter:  # "with" also closes the painter after an error. An open one can crash Qt
                self.draw(painter)
        except Exception as e:
            show_routine_error(e, "The tiles of the cores can't be drawn")

    @logged_routine
    def draw(self, painter : QPainter):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)  # smooth corners
        for number, (percent, _) in enumerate(self.tiles):
            area = self.tile_area(number)
            painter.setPen(Qt.PenStyle.NoPen)  # no line around the tile
            painter.setBrush(QColor(self.theme.tile_color(percent)))
            painter.drawRoundedRect(area, 4, 4)
            painter.setPen(QColor(self.theme.tile_text_color(percent)))
            painter.drawText(area, Qt.AlignmentFlag.AlignCenter, f"{percent}%")

    # Qt sends everything that happens to the grid through this method. We only answer one question:
    # "the mouse is not moving, do you have a help text for this place?"
    @logged_routine
    def event(self, event) -> bool:
        try:
            if event.type() == QEvent.Type.ToolTip:
                for number, (_, text) in enumerate(self.tiles):
                    if self.tile_area(number).contains(QPointF(event.pos())):
                        QToolTip.showText(event.globalPos(), text, self)
                        return True
                QToolTip.hideText()
        except Exception as e:
            show_routine_error(e, "The help text of a tile can't be shown")
        return super().event(event)
