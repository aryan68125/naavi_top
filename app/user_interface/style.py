# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from dataclasses import asdict, dataclass
from math import ceil
from string import Template

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from log_keeping.call_log import logged, logged_routine

HOT_ABOVE = 85  # in degrees Celsius. A higher temperature is shown in red

# Works like CSS on a web page. Every $name is a gap that is filled with a colour of the theme
STYLE_SHEET = Template("""
    QWidget { background: $background; color: $text; font-size: 14px; }
    QLabel#title { font-size: 22px; font-weight: 600; }
    QLabel#value { font-size: 18px; font-weight: 600; }
    QLabel#value[hot="true"] { color: $hot; }
    QLabel#small { color: $small_text; font-size: 13px; }
    QPushButton { background: $panel; border: 1px solid $line; border-radius: 6px; padding: 4px 12px; }
    QPushButton:hover { background: $line; }
    QMenuBar { background: $panel; border-bottom: 1px solid $line; }
    QMenuBar::item { background: none; padding: 6px 10px; }
    QMenuBar::item:selected { background: $line; }
    QMenu { background: $panel; border: 1px solid $line; }
    QMenu::item { background: none; padding: 6px 24px; }
    QMenu::item:selected { background: $line; }
    QMenu::item:disabled { color: $small_text; }
    QProgressBar { border: none; border-radius: 4px; max-height: 14px; }
    QProgressBar::chunk { border-radius: 4px; }
    QProgressBar#gpu { background: $gpu_empty; }
    QProgressBar#gpu::chunk { background: $gpu; }
    QProgressBar#vram { background: $vram_empty; }
    QProgressBar#vram::chunk { background: $vram; }
    QProgressBar#gpu_clock { background: $gpu_clock_empty; }
    QProgressBar#gpu_clock::chunk { background: $gpu_clock; }
    QProgressBar#vram_clock { background: $vram_clock_empty; }
    QProgressBar#vram_clock::chunk { background: $vram_clock; }
    QProgressBar#card { background: $card_empty; }
    QProgressBar#card::chunk { background: $card; }
    QTableWidget { border: none; }
    QHeaderView::section { background: $background; color: $small_text; padding: 4px 3px;
                           border: none; border-bottom: 1px solid $line; }
    QScrollBar:vertical { width: 10px; }
    QScrollBar::handle { background: $line; border-radius: 4px; min-height: 24px; }
    QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
    QScrollBar::add-page, QScrollBar::sub-page { background: none; }
    QFrame#error { background: $panel; border: 1px solid $line; border-radius: 8px; }
    QFrame#error QLabel { background: none; }
    QLabel#message { font-size: 15px; }
    QLabel#heading { font-size: 15px; font-weight: 600; }
    QLabel#small_heading { font-weight: 600; }
    QTextEdit { background: $background; border: 1px solid $line; border-radius: 6px; padding: 4px;
                font-family: monospace; font-size: 13px; }
    QToolTip { background: $panel; color: $text; border: 1px solid $line; padding: 4px; }
""")


# All colours of the window
@dataclass
class Theme():
    background : str
    panel : str         # the menus, the buttons and the help texts
    line : str          # thin lines and the scroll bar
    text : str
    small_text : str
    gpu : str           # green, for the bar and for the line in the chart
    gpu_empty : str     # the empty part of the bar
    vram : str          # yellow
    vram_empty : str
    gpu_clock : str     # purple
    gpu_clock_empty : str
    vram_clock : str    # turquoise
    vram_clock_empty : str
    card : str          # blue, for the power of the whole card
    card_empty : str
    temperature : str   # orange, for the line in the chart
    hot : str           # red, for a temperature above HOT_ABOVE
    tiles : list[str]   # 0%, 1 to 25%, 26 to 50%, 51 to 75%, 76 to 100%

    @logged
    def style_sheet(self) -> str:
        return STYLE_SHEET.substitute(asdict(self))

    @logged_routine
    def tile_color(self, percent : int) -> str:
        return self.tiles[ceil(percent / 25)]

    # The normal text can't be read on the strongest green
    @logged_routine
    def tile_text_color(self, percent : int) -> str:
        return self.background if percent > 75 else self.text


DARK = Theme(
    background="#0d1117", panel="#151b23", line="#3d444d", text="#f0f6fc", small_text="#9198a1",
    gpu="#2ea043", gpu_empty="#033a16", vram="#eac54f", vram_empty="#3d3000",
    gpu_clock="#9f6ad5", gpu_clock_empty="#3e1d5c", vram_clock="#2db2b0", vram_clock_empty="#003939",
    card="#4493f8", card_empty="#0c2d6b", temperature="#c56141", hot="#ff1f1f",
    tiles=["#151b23", "#033a16", "#196c2e", "#2ea043", "#56d364"],
)
LIGHT = Theme(
    background="#ffffff", panel="#f6f8fa", line="#d1d9e0", text="#1f2328", small_text="#59636e",
    gpu="#1a7f37", gpu_empty="#dafbe1", vram="#d4a000", vram_empty="#fff8c5",
    gpu_clock="#9f6ad5", gpu_clock_empty="#f4ecfe", vram_clock="#2db2b0", vram_clock_empty="#d2f9f8",
    card="#0969da", card_empty="#ddf4ff", temperature="#c56141", hot="#d00000",
    tiles=["#eff2f5", "#aceebb", "#4ac26b", "#2da44e", "#116329"],
)


# Is the system in dark mode? Qt can tell us since version 6.5.
# In older versions, we look at the colour of a normal window: is it dark?
@logged_routine
def system_theme() -> Theme:
    system = QApplication.styleHints()
    if hasattr(system, "colorScheme"):
        is_dark = system.colorScheme() == Qt.ColorScheme.Dark
    else:
        is_dark = QApplication.palette().window().color().lightness() < 128
    return DARK if is_dark else LIGHT


# The theme for an entry of the menu "Theme": "dark", "light" or "system"
@logged_routine
def chosen_theme(choice : str) -> Theme:
    if choice == "system":
        return system_theme()
    return LIGHT if choice == "light" else DARK


# Memory in the same unit that nvidia-smi uses: 1 MiB = 1024 x 1024 bytes
@logged_routine
def memory_text(number_of_bytes : int) -> str:
    return f"{number_of_bytes / 1024**2:,.0f} MiB"


# A measurement with its unit, for example "51 °C". None = there is no measurement
@logged_routine
def value_text(value : float | None, unit : str) -> str:
    return "not available" if value is None else f"{value:,.0f} {unit}"


# Does this temperature have to be red? None = there is no measurement
@logged_routine
def is_hot(celsius : int | None) -> bool:
    return celsius is not None and celsius > HOT_ABOVE
