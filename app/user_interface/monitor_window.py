# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from collections import deque

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from data_models.gpu_data_model import GpuSnapshot
from gpu_reading.gpu_reader import GpuError, GpuReader
from user_interface.history_chart import SECONDS_TO_SHOW, HistoryChart
from user_interface.program_table import ProgramTable
from user_interface.style import DARK, LIGHT, Theme, memory_text, system_theme
from user_interface.tile_grid import TileGrid
from user_interface.usage_bar import Headline, UsageBar

MILLISECONDS_BETWEEN_READINGS = 1_000


class MonitorWindow(QWidget):
    def __init__(self, reader : GpuReader):
        super().__init__()
        self.reader = reader
        self.info = reader.read_info()
        self.history = deque(maxlen=SECONDS_TO_SHOW + 1)  # + 1, because "now" is second 0
        self.last_system_theme = None  # refresh() finds out if the system is dark or light
        self.create_widgets()
        self.refresh()
        # from now on, Qt calls refresh() once per second
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(MILLISECONDS_BETWEEN_READINGS)

    # Creates everything once, from top to bottom
    def create_widgets(self):
        self.setWindowTitle("GPU Monitor")
        self.resize(700, 860)

        title = QLabel(self.info.name)
        title.setObjectName("title")
        self.theme_button = QPushButton()
        self.theme_button.clicked.connect(self.switch_theme)
        self.details = QLabel()
        self.details.setObjectName("small")
        self.gpu_bar = UsageBar("GPU usage", "gpu")
        self.vram_bar = UsageBar("VRAM usage", "vram")
        self.history_chart = HistoryChart()
        self.cores = Headline("Cores in use")
        self.core_grid = TileGrid(columns=12)
        explanation = QLabel(
            f"One tile = {self.info.cores_per_group} cores. NVIDIA gives one number for all cores together,\n"
            "so every tile shows the same upper limit."
        )
        explanation.setObjectName("small")
        self.program_count = Headline("Programs on the GPU")
        self.program_table = ProgramTable()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)
        first_line = QHBoxLayout()
        first_line.addWidget(title)
        first_line.addStretch()
        first_line.addWidget(self.theme_button)
        layout.addLayout(first_line)
        for widget in (self.details, self.gpu_bar, self.vram_bar, self.history_chart, self.cores, self.core_grid,
                       explanation, self.program_count, self.program_table):
            layout.addWidget(widget)

    # Runs once per second: asks the system and the GPU, and shows the answers
    def refresh(self):
        self.follow_system()
        try:
            self.show_snapshot(self.reader.read_snapshot())
        except GpuError as e:
            self.details.setText(f"The GPU doesn't answer: {e}")

    def show_snapshot(self, now : GpuSnapshot):
        self.details.setText(f"Device ID {self.info.device_id}   |   {memory_text(self.info.total_vram)} VRAM, "
                             f"{memory_text(now.free_vram)} available")
        self.gpu_bar.show_usage(now.gpu_percent, f"{now.gpu_percent}%")
        vram_percent = round(100 * now.used_vram / self.info.total_vram)
        self.vram_bar.show_usage(vram_percent, f"{memory_text(now.used_vram)}   {vram_percent}%")
        self.history.append((now.gpu_percent, vram_percent))
        self.history_chart.show_history(self.history)
        self.show_cores(now.gpu_percent)
        self.program_count.show_value(str(len(now.programs)))
        self.program_table.show_programs(now.programs)

    # The driver only tells for how much of the time the GPU was busy. No core can work longer than that,
    # so this percentage is the upper limit for every core
    def show_cores(self, gpu_percent : int):
        total = self.info.total_cores
        if total == 0:
            self.cores.show_value("unknown")
            return
        busy = round(total * gpu_percent / 100)
        self.cores.show_value(f"at most {busy:,} of {total:,}")
        groups = total // self.info.cores_per_group
        tiles = [(gpu_percent, f"Core group {number} of {groups}") for number in range(1, groups + 1)]
        self.core_grid.show_tiles(tiles)

    # When the system changes between dark and light, the window does the same
    def follow_system(self):
        theme = system_theme()
        if theme is not self.last_system_theme:
            self.last_system_theme = theme
            self.use_theme(theme)

    # The button: from dark to light, or back
    def switch_theme(self):
        self.use_theme(LIGHT if self.theme is DARK else DARK)

    # Qt's own widgets get their colours from the style sheet. The two widgets that we draw ourselves get the theme
    def use_theme(self, theme : Theme):
        self.theme = theme
        self.history_chart.theme = theme
        self.core_grid.theme = theme
        self.setStyleSheet(theme.style_sheet())
        self.theme_button.setText("Light mode" if theme is DARK else "Dark mode")
