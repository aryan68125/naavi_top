# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from collections import deque

from PyQt6.QtCore import QSettings, QTimer
from PyQt6.QtWidgets import QFrame, QGridLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from data_models.gpu_data_model import GpuSensors, GpuSnapshot
from error_handling.safety_net import show_error, show_routine_error
from gpu_reading.gpu_reader import GpuError, GpuReader
from log_keeping.call_log import logged, logged_routine, step
from user_interface.history_chart import SECONDS_TO_SHOW, HistoryChart
from user_interface.main_menu import MainMenu
from user_interface.program_table import ProgramTable
from user_interface.style import Theme, chosen_theme, is_hot, memory_text, value_text
from user_interface.tile_grid import TileGrid
from user_interface.usage_bar import Headline, UsageBar

MILLISECONDS_BETWEEN_READINGS = 1_000


class MonitorWindow(QWidget):
    @logged
    def __init__(self, reader : GpuReader):
        super().__init__()
        self.reader = reader
        self.info = reader.read_info()
        self.history = deque(maxlen=SECONDS_TO_SHOW + 1)  # + 1, because "now" is second 0
        self.settings = QSettings("gpu-monitor", "settings")  # the file ~/.config/gpu-monitor/settings.conf
        self.theme_choice = self.settings.value("theme", "dark")  # "dark", "light" or "system"
        step(f"the chosen theme is {self.theme_choice}")
        self.theme = None  # refresh() finds out which colours belong to the choice
        self.create_widgets()
        self.main_menu = MainMenu(self)
        self.refresh()
        # from now on, Qt calls refresh() once per second
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(MILLISECONDS_BETWEEN_READINGS)

    # Creates everything once, from top to bottom
    @logged
    def create_widgets(self):
        self.setWindowTitle("GPU Monitor")
        self.setMinimumSize(620, 400)
        self.resize(700, 992)  # high enough for everything, even with the line for the menus

        title = QLabel(self.info.name)
        title.setObjectName("title")
        title.setWordWrap(True)  # a very long name continues in a second line
        self.details = QLabel()
        self.details.setObjectName("small")
        self.gpu_bar = UsageBar("GPU usage", "gpu")
        self.vram_bar = UsageBar("VRAM usage", "vram")
        self.gpu_clock_bar = UsageBar("GPU clock", "gpu_clock")
        self.vram_clock_bar = UsageBar("VRAM clock", "vram_clock")
        self.power_bar = UsageBar("Power", "card")
        self.gpu_temperature = Headline("GPU temperature")
        self.fan = Headline("Fan")  # no bar, because nobody tells us the highest speed of a laptop's fan
        self.throttling = Headline("Throttling")
        self.history_chart = HistoryChart(self.info.max_gpu_clock, self.info.max_vram_clock)
        self.cores = Headline("Cores in use")
        self.core_grid = TileGrid(columns=12)
        explanation = QLabel(
            f"One tile = {self.info.cores_per_group} cores. NVIDIA gives one number for all cores together,\n"
            "so every tile shows the same upper limit."
        )
        explanation.setObjectName("small")
        self.program_count = Headline("Programs on the GPU")
        self.program_table = ProgramTable()

        # everything is inside of a scroll area, so the window also fits on a small screen
        content = QWidget()
        scroll_area = QScrollArea()
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setWidgetResizable(True)  # the content grows with the window
        scroll_area.setWidget(content)
        window_layout = QVBoxLayout(self)
        window_layout.setContentsMargins(0, 0, 0, 0)
        window_layout.addWidget(scroll_area)

        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(self.details)
        layout.addLayout(self.create_bars())
        for widget in (self.gpu_temperature, self.fan, self.throttling, self.history_chart, self.cores,
                       self.core_grid, explanation, self.program_count, self.program_table):
            layout.addWidget(widget)

    # Two columns: the chip on the left, its memory on the right. The power belongs to the whole card,
    # so its bar is as wide as both columns
    @logged
    def create_bars(self) -> QGridLayout:
        grid = QGridLayout()
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(10)
        rows = [(self.gpu_bar, self.vram_bar), (self.gpu_clock_bar, self.vram_clock_bar)]
        for row, bars in enumerate(rows):
            for column, bar in enumerate(bars):
                grid.addWidget(bar, row, column)
                grid.setColumnStretch(column, 1)  # both columns get the same width
        grid.addWidget(self.power_bar, len(rows), 0, 1, 2)  # the next row, column 0, 1 row high, 2 columns wide
        return grid

    # Runs once per second: asks the system and the GPU, and shows the answers
    @logged_routine
    def refresh(self):
        try:
            self.follow_desktop()
        except Exception as e:
            show_routine_error(e, "GPU Monitor can't follow the settings of your desktop")
        try:
            self.show_snapshot(self.reader.read_snapshot())
        except GpuError as e:
            self.details.setText(f"The GPU doesn't answer: {e}")
            show_routine_error(e, "GPU Monitor can't read the graphics card", "It tries again every second.")
        except Exception as e:
            show_routine_error(e, "GPU Monitor can't show the newest numbers", "It tries again every second.")

    @logged_routine
    def show_snapshot(self, now : GpuSnapshot):
        self.details.setText(f"Device ID {self.info.device_id}   |   {memory_text(self.info.total_vram)} VRAM, "
                             f"{memory_text(now.free_vram)} available")
        self.gpu_bar.show_usage(now.gpu_percent, f"{now.gpu_percent}%")
        vram_percent = round(100 * now.used_vram / self.info.total_vram)
        self.vram_bar.show_usage(vram_percent, f"{memory_text(now.used_vram)}   {vram_percent}%")
        self.history.append((now.gpu_percent, vram_percent, now.sensors.gpu_clock, now.sensors.vram_clock,
                             now.sensors.gpu_temperature))
        self.history_chart.show_history(self.history)
        self.show_sensors(now.sensors)
        self.show_cores(now.gpu_percent)
        self.program_count.show_value(str(len(now.programs)))
        self.program_table.show_programs(now.programs)

    @logged_routine
    def show_sensors(self, now : GpuSensors):
        self.show_share(self.gpu_clock_bar, now.gpu_clock, self.info.max_gpu_clock, "MHz")
        self.show_share(self.vram_clock_bar, now.vram_clock, self.info.max_vram_clock, "MHz")
        self.show_share(self.power_bar, now.power, now.power_limit, "W")
        self.gpu_temperature.show_value(value_text(now.gpu_temperature, "°C"), hot=is_hot(now.gpu_temperature))
        self.show_fan(now.fan_rpm, now.fan_percent)
        self.show_throttling(now.throttling)

    # A measurement and its highest value, for example "38 of 95 W". Without a highest value there is no bar
    @logged_routine
    def show_share(self, bar : UsageBar, value : float | None, highest : float | None, unit : str):
        if value is None or not highest:
            bar.show_usage(None, value_text(value, unit))
            return
        bar.show_usage(round(100 * value / highest), f"{value:,.0f} of {highest:,.0f} {unit}")

    # 0 RPM is a real answer: many fans stand still while the GPU is cool
    @logged_routine
    def show_fan(self, rpm : int | None, percent : int | None):
        texts = []
        if rpm is not None:
            texts.append(f"{rpm:,} RPM")
        if percent is not None:
            texts.append(f"{percent}%")
        self.fan.show_value("   ".join(texts) or value_text(None, "RPM"))

    @logged_routine
    def show_throttling(self, reasons : list[str] | None):
        if reasons is None:
            self.throttling.show_value(value_text(None, ""))
        else:
            self.throttling.show_value(f"Yes: {', '.join(reasons)}" if reasons else "No")

    # The driver only tells for how much of the time the GPU was busy. No core can work longer than that,
    # so this percentage is the upper limit for every core
    @logged_routine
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

    # Two things can change on the desktop at any time: dark or light mode, and the place for the menus
    @logged_routine
    def follow_desktop(self):
        self.main_menu.follow_desktop()
        theme = chosen_theme(self.theme_choice)
        if theme is not self.theme:
            self.use_theme(theme)

    # A click in the menu "Theme". The program remembers the choice for the next start
    @logged
    def choose_theme(self, choice : str):
        self.theme_choice = choice
        try:
            self.follow_desktop()
        except Exception as e:
            show_error(e, "GPU Monitor can't change its colours")
        try:
            self.save_theme(choice)
        except Exception as e:
            show_error(e, "GPU Monitor can't save your theme", "You have to choose it again after the next start.")

    # Qt raises no error if it can't write the file, so we have to ask
    @logged
    def save_theme(self, choice : str):
        self.settings.setValue("theme", choice)
        self.settings.sync()  # writes the file now, and not some time later
        if self.settings.status() == QSettings.Status.AccessError:
            raise OSError(f"AccessError: {self.settings.fileName()}")

    # Qt's own widgets get their colours from the style sheet. The two widgets that we draw ourselves get the theme
    @logged
    def use_theme(self, theme : Theme):
        self.theme = theme
        self.history_chart.theme = theme
        self.core_grid.theme = theme
        self.setStyleSheet(theme.style_sheet())
