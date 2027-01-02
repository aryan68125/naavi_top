# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

import os

from PyQt6.QtDBus import QDBusConnection, QDBusMessage
from PyQt6.QtWidgets import QApplication

from log_keeping.call_log import logged_routine, step

# On the D-Bus, programs sign up with a name so that others can find them. KDE Plasma uses these names
MENU_PLACES = "org.kde.kappmenuview"  # everybody who can show the menu of another program
MENU_SERVICE = "com.canonical.AppMenu.Registrar"  # Qt only gives a menu away while somebody has this name
WINDOW_MANAGER = "org.kde.KWin"


# Several programs can sign up for the same name. An empty set = nobody has it, or there is no D-Bus
@logged_routine
def programs_with_name(name : str) -> set[str]:
    answer = QDBusConnection.sessionBus().interface().call("ListQueuedOwners", name)
    if answer.type() != QDBusMessage.MessageType.ReplyMessage:
        step(f"no answer about {name}")
        return set()
    return set(answer.arguments()[0])


# Is the widget "Global Menu" in a panel of KDE Plasma?
@logged_routine
def has_global_menu() -> bool:
    # In Plasma 5 with Wayland, Qt 6 would give the menu away, but KDE could not show it
    if os.environ.get("KDE_SESSION_VERSION") == "5" and QApplication.platformName() == "wayland":
        return False
    # The window manager signs up too, if the title bars have a menu button. But that is not the widget
    widgets = programs_with_name(MENU_PLACES) - programs_with_name(WINDOW_MANAGER)
    return bool(widgets) and bool(programs_with_name(MENU_SERVICE))
