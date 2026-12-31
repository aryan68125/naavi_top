# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from dataclasses import asdict, dataclass
from math import ceil
from string import Template

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

# Works like CSS on a web page. Every $name is a gap that is filled with a colour of the theme
STYLE_SHEET = Template("""
    QWidget { background: $background; color: $text; font-size: 14px; }
    QLabel#title { font-size: 22px; font-weight: 600; }
    QLabel#value { font-size: 18px; font-weight: 600; }
    QLabel#small { color: $small_text; font-size: 13px; }
    QPushButton { background: $panel; border: 1px solid $line; border-radius: 6px; padding: 4px 12px; }
    QPushButton:hover { background: $line; }
    QProgressBar { border: none; border-radius: 4px; max-height: 14px; }
    QProgressBar::chunk { border-radius: 4px; }
    QProgressBar#gpu { background: $gpu_empty; }
    QProgressBar#gpu::chunk { background: $gpu; }
    QProgressBar#vram { background: $vram_empty; }
    QProgressBar#vram::chunk { background: $vram; }
    QTableWidget { border: none; }
    QHeaderView::section { background: $background; color: $small_text; padding: 4px 3px;
                           border: none; border-bottom: 1px solid $line; }
    QScrollBar:vertical { width: 10px; }
    QScrollBar::handle { background: $line; border-radius: 4px; min-height: 24px; }
    QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
    QScrollBar::add-page, QScrollBar::sub-page { background: none; }
    QToolTip { background: $panel; color: $text; border: 1px solid $line; padding: 4px; }
""")


# All colours of the window
@dataclass
class Theme():
    background : str
    panel : str         # the button and the help texts
    line : str          # thin lines and the scroll bar
    text : str
    small_text : str
    gpu : str           # green, for the bar and for the line in the chart
    gpu_empty : str     # the empty part of the bar
    vram : str          # yellow
    vram_empty : str
    tiles : list[str]   # 0%, 1 to 25%, 26 to 50%, 51 to 75%, 76 to 100%

    def style_sheet(self) -> str:
        return STYLE_SHEET.substitute(asdict(self))

    def tile_color(self, percent : int) -> str:
        return self.tiles[ceil(percent / 25)]

    # The normal text can't be read on the strongest green
    def tile_text_color(self, percent : int) -> str:
        return self.background if percent > 75 else self.text


DARK = Theme(
    background="#0d1117", panel="#151b23", line="#3d444d", text="#f0f6fc", small_text="#9198a1",
    gpu="#2ea043", gpu_empty="#033a16", vram="#eac54f", vram_empty="#3d3000",
    tiles=["#151b23", "#033a16", "#196c2e", "#2ea043", "#56d364"],
)
LIGHT = Theme(
    background="#ffffff", panel="#f6f8fa", line="#d1d9e0", text="#1f2328", small_text="#59636e",
    gpu="#1a7f37", gpu_empty="#dafbe1", vram="#d4a000", vram_empty="#fff8c5",
    tiles=["#eff2f5", "#aceebb", "#4ac26b", "#2da44e", "#116329"],
)


# Is the system in dark mode? Qt can tell us since version 6.5.
# In older versions, we look at the colour of a normal window: is it dark?
def system_theme() -> Theme:
    system = QApplication.styleHints()
    if hasattr(system, "colorScheme"):
        is_dark = system.colorScheme() == Qt.ColorScheme.Dark
    else:
        is_dark = QApplication.palette().window().color().lightness() < 128
    return DARK if is_dark else LIGHT


# Memory in the same unit that nvidia-smi uses: 1 MiB = 1024 x 1024 bytes
def memory_text(number_of_bytes : int) -> str:
    return f"{number_of_bytes / 1024**2:,.0f} MiB"
