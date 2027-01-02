# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.QtWidgets import QApplication, QMenuBar, QWidget

from error_handling.safety_net import show_routine_error
from log_keeping.call_log import logged, logged_routine, step
from user_interface.global_menu import has_global_menu
from user_interface.updates import Updates, open_page

# The & marks the letter for the keyboard: Alt+T opens the menu "Theme"
THEME_CHOICES = {"&Dark": "dark", "&Light": "light", "&Follow System": "system"}
LINKS = {"&GitHub": "https://github.com/aryan68125", "&LinkedIn": "https://www.linkedin.com/in/aditya-k-610796243"}


# The menus of the program. They are in the global menu of KDE Plasma, or inside of the window if there is none
class MainMenu():
    @logged
    def __init__(self, window : QWidget):
        self.window = window
        self.updates = Updates(window)
        self.menus = {
            "&Theme": self.create_theme_entries(),
            "&Updates": self.updates.entries.actions(),
            "&About": self.create_links(),
        }
        self.is_global = None  # follow_desktop() finds out

    @logged
    def create_theme_entries(self) -> list[QAction]:
        group = QActionGroup(self.window)  # only one entry of a group can be chosen
        for text, choice in THEME_CHOICES.items():
            entry = group.addAction(text)
            entry.setData(choice)
            entry.setCheckable(True)
            entry.setChecked(choice == self.window.theme_choice)
        group.triggered.connect(lambda entry: self.window.choose_theme(entry.data()))
        return group.actions()

    @logged
    def create_links(self) -> list[QAction]:
        entries = []
        for text, address in LINKS.items():
            entry = QAction(text, self.window)
            entry.triggered.connect(lambda checked, page=address: open_page(page))
            entries.append(entry)
        return entries

    # Somebody can add or remove the global menu at any time, so the window calls this once per second
    @logged_routine
    def follow_desktop(self):
        try:
            is_global = has_global_menu()
        except Exception as e:
            is_global = False  # the window is the safe place for the menus
            show_routine_error(e, "GPU Monitor can't ask your desktop about the global menu",
                               "The menus are in the window.")
        if is_global is not self.is_global:
            self.is_global = is_global
            self.create_menu_bar()

    # Qt decides only once where a menu bar is shown: when it is created. So we create a new one for the new place.
    # The entries stay the same, and with them everything that they remember, for example the chosen theme
    @logged
    def create_menu_bar(self):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_DontUseNativeMenuBar, not self.is_global)
        step(f"the menus are in the {'panel' if self.is_global else 'window'}")
        layout = self.window.layout()
        old_bar, new_bar = layout.menuBar(), QMenuBar(self.window)
        # KDE can also show the titles below each other, with a ">" behind each of them. Versions 6.5.3 to 6.8.4 forget
        # the space before the ">". The text behind a tab is a keyboard shortcut, and KDE always leaves space for it.
        # So we give every title an empty one
        empty_shortcut = "\t" if self.is_global else ""
        for title, entries in self.menus.items():
            new_bar.addMenu(title + empty_shortcut).addActions(entries)
        layout.setMenuBar(new_bar)
        if old_bar:
            old_bar.deleteLater()
