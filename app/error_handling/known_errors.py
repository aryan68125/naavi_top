# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

LOGIN_PAGE = ("Your Wi-Fi has a login page, for example in a hotel or a train. Open any page in your browser, log in, "
              "and try it again.")
NETWORK_FILTER = ("An ad blocker, a virus scanner or the network of your company or school blocks GitHub. Try it in "
                  "another network.")
INSTALL_AGAIN = "The installation is damaged. Install the package of GPU Monitor again."

# Each entry has three parts: what to look for in the exact error, the second half of the message (after "because"),
# and the possible causes with their solutions, the most likely one first.
# The first entry that fits is used, so a special error has to be above a general one.
# Linux translates its error texts into the language of the user. So we look for the numbers: [Errno 28] = disk full
KNOWN_ERRORS = [
    # --- the computer
    (r"\[Errno (28|122)\]|No space left|enough free space|disk is full", "the disk is full", [
        "There is no free space left. Empty the trash, and delete files that you don't need any more.",
        "Only the folder /tmp for temporary files is full. On most systems, a restart of the computer empties it.",
        "On the computer of a company or a school, your account can have its own limit. Ask the administrator.",
    ]),
    (r"\[Errno 30\]|Read-only file system", "the disk is write-protected", [
        "Linux has found an error on the disk and protects it. Save your important files on another disk, and restart "
        "the computer, so that Linux can repair it.",
        "The files are on a USB stick or a memory card that is locked. Unlock it.",
    ]),
    (r"\[Errno 5\]|disk I/O error|Input/output error", "the disk didn't answer correctly", [
        "The disk is starting to break. Save your important files on another disk first. Then check it, for example "
        "with the program Disks.",
        "A cable is loose, or the drive was disconnected. Connect it again.",
    ]),
    (r"MemoryError|NVMLError_Memory|\[Errno 12\]|start new thread", "the memory of the computer is full", [
        "Other programs need nearly all of it. Close some of them, for example a game or a browser with many tabs.",
        "GPU Monitor needs too much memory itself. Close it and start it again.",
    ]),
    (r"\[Errno (1|13)\]|AccessError|readonly database|unable to open database", "a file can't be opened or written", [
        "The file belongs to the administrator, for example because it was copied with \"sudo\". In a terminal, "
        "\"sudo chown -R $USER: FOLDER\" gives you back a folder and everything in it.",
        "The disk is full or write-protected.",
    ]),
    (r"\[Errno (23|24)\]", "too many files are open", [
        "GPU Monitor opens files and doesn't close them. This is a mistake in it. Close it and start it again.",
        "Another program has opened too many files. Restart the computer.",
    ]),
    (r"database is locked", "another program is using the same file", [
        "GPU Monitor was started twice. Close one of the two windows.",
        "You have opened the file log_files.db in another program. Close it there.",
    ]),

    # --- the graphics card
    (r"NVMLError_LibraryNotFound", "the NVIDIA driver isn't installed", [
        "This computer has no NVIDIA driver, or only a part of it. On Ubuntu, \"sudo ubuntu-drivers install\" in a "
        "terminal installs it. Restart the computer afterwards.",
        "This computer has no graphics card from NVIDIA. GPU Monitor can't read cards from AMD and Intel.",
    ]),
    (r"NVMLError_DriverNotLoaded", "the NVIDIA driver isn't running", [
        "Linux was updated, and the driver doesn't fit any more. Restart the computer. If this doesn't help, install "
        "the driver again.",
        "Secure Boot blocks the driver. Install the driver again, restart the computer, and choose \"Enroll MOK\" in "
        "the blue window that appears before Linux starts.",
        "Your laptop only uses its built-in graphics, to save power. On Ubuntu, \"sudo prime-select on-demand\" and a "
        "restart switch the NVIDIA card on again.",
        "The driver doesn't fit your card, or there is no NVIDIA card. On Ubuntu, \"ubuntu-drivers devices\" shows "
        "your card and its drivers.",
    ]),
    (r"NVMLError_LibRmVersionMismatch", "the NVIDIA driver was updated and needs a restart", [
        "Your system has installed a new driver in the background, but the old one is still running. Restart the "
        "computer.",
        "If a restart doesn't help, parts of two drivers are installed. Remove all NVIDIA packages, and install one "
        "driver again.",
    ]),
    (r"NVMLError_(GpuNotFound|InvalidArgument)", "the NVIDIA driver can't find a graphics card", [
        "Your laptop has switched the NVIDIA card off. On Ubuntu, \"sudo prime-select on-demand\" and a restart switch "
        "it on again.",
        "The driver doesn't fit your card. Cards from the RTX 50 series on need the driver with \"open\" in its name, "
        "and the GTX 900 and GTX 10 series need version 580 or older.",
        "A virtual machine is using the card. Shut it down, and restart the computer.",
    ]),
    (r"NVMLError_(GpuIsLost|ResetRequired|Unknown)", "the NVIDIA driver has lost the connection to the card", [
        "The card didn't wake up after the computer was asleep or has saved power. Save your work, shut the computer "
        "down completely, and start it again.",
        "The card is too hot or doesn't get enough power. Check the fans, and in a desktop computer also the power "
        "cables of the card.",
        "The driver or the BIOS has a mistake. Install the newest version of both.",
        "If it happens again and again, the card can be broken. Ask the shop where you bought it.",
    ]),
    (r"NVMLError_InsufficientPower", "the graphics card doesn't get enough power", [
        "A power cable of the card is missing or loose. Switch the computer off, unplug it, and connect all power "
        "cables of the card.",
    ]),
    (r"NVMLError_NoPermission", "it isn't allowed to talk to the graphics card", [
        "GPU Monitor was started inside of another program that hides the card, for example in a container. Start it "
        "from your menu.",
        "On this computer, only members of the group \"video\" can use the card. Ask the administrator.",
    ]),
    (r"NVMLError_(NotSupported|FunctionNotFound|ArgumentVersionMismatch)", "the NVIDIA driver can't answer this", [
        "The driver is too old. GPU Monitor needs version 510 or newer. \"nvidia-smi\" in a terminal shows your "
        "version.",
        "Your card is too old, or a special one, and doesn't have this number.",
    ]),
    (r"NVMLError", "the NVIDIA driver has reported a problem", [
        "The driver was installed or updated, and the computer wasn't restarted after that. Restart it.",
        "This version of the driver has a mistake. Install another version.",
    ]),

    # --- the connection to GitHub
    (r"CERTIFICATE_VERIFY_FAILED.*(not yet valid|expired)", "the clock of your computer seems to be wrong", [
        "The date or the time is wrong. Switch on the automatic time in the settings of your system.",
        NETWORK_FILTER,
    ]),
    (r"CERTIFICATE_VERIFY_FAILED.*mismatch", "another computer has answered in the place of GitHub", [
        LOGIN_PAGE,
        NETWORK_FILTER,
    ]),
    (r"CERTIFICATE_VERIFY_FAILED", "nobody can confirm that the answer comes from GitHub", [
        "A virus scanner or the network of your company or school reads encrypted connections. Try it in another "
        "network, or ask the administrator.",
        "The list of trusted certificates is missing. \"sudo apt install --reinstall ca-certificates\" in a terminal "
        "brings it back.",
    ]),
    (r"\[Errno (-3|100|101|113)\]", "your computer has no connection to the internet", [
        "The Wi-Fi is off, or a cable isn't connected. Check if your browser can open a page.",
        "The computer was asleep, and the network isn't ready yet. Try it again in a few seconds.",
        "The VPN or the router has a problem. Switch the VPN off, or restart the router.",
    ]),
    (r"\[Errno (-2|-5)\]", "your network can't find GitHub", [
        NETWORK_FILTER,
        "The VPN or the router has a problem. Switch the VPN off, or restart the router.",
    ]),
    (r"\[Errno (104|111)\]|RemoteDisconnected|SSLEOFError|RECORD_LAYER|WRONG_VERSION|Tunnel connection|HTTP Error 511",
     "something in your network refuses the connection", [
        LOGIN_PAGE,
        NETWORK_FILTER,
        "The network settings of your system contain a proxy that doesn't work. Correct it or switch it off.",
    ]),
    (r"timed out|\[Errno 110\]|IncompleteRead", "the connection was too slow or has stopped", [
        "The signal of your Wi-Fi is weak, or somebody else needs the whole connection. Try it again later.",
        LOGIN_PAGE,
        "GitHub is slow right now. Try it again in a few minutes.",
    ]),
    (r"HTTP Error (403|429)", "GitHub got too many questions from your internet address", [
        "GitHub answers 60 questions per hour for every address. With a VPN, in an office or in a mobile network, you "
        "share your address with many people. Try it again in an hour, or without the VPN.",
        NETWORK_FILTER,
    ]),
    (r"HTTP Error 404", "GitHub doesn't have this file", [
        "The newest version is being exchanged right now, or there is none. Your computer is fine. Try it again later.",
    ]),
    (r"HTTP Error 5", "GitHub has a problem", [
        "GitHub has too much to do or is being repaired. Try it again in a few minutes. The page githubstatus.com "
        "shows known problems.",
    ]),
    (r"wrong checksum|did NOT match", "the downloaded file is damaged", [
        "A part of it got lost on the way. Nothing was installed. Try it again.",
        "A virus scanner or a filter in your network has changed the file. Try it in another network, and don't "
        "install the file by hand.",
    ]),
    (r"answer from GitHub can't be read", "GitHub has answered in an unexpected way", [
        LOGIN_PAGE,
        "GitHub works in a new way, and this version of GPU Monitor is too old for it. Download the newest version in "
        "your browser.",
    ]),
    (r"has no package", "the newest version has no file to install", [
        "The new version is being published right now. Try it again in a few minutes.",
    ]),
    (r"no program has opened", "no browser was found", [
        "The package xdg-utils is missing. It finds your browser for other programs. \"sudo apt install xdg-utils\" in "
        "a terminal installs it.",
        "No browser is installed. Install one, for example Firefox.",
    ]),

    # --- the installation of an update: pkexec asks for the password, and apt installs the package
    (r"(accessing|executing) /usr/libexec", "a file of GPU Monitor is missing", [INSTALL_AGAIN]),
    (r"Not authorized", "it wasn't confirmed with the password of an administrator", [
        "The window for the password was closed. Nothing has changed, and you can try it again at any time.",
        "The password was wrong. Check the Caps Lock key, and try it again.",
        "Your account isn't allowed to install programs. Ask the administrator of this computer.",
    ]),
    (r"authentication agent|Error (getting|checking)", "your desktop didn't ask for the password", [
        "The part of the system that asks for passwords has stopped. Restart the computer.",
        "A small desktop like i3 or Sway doesn't have this part. Install the package lxpolkit, and start it.",
    ]),
    (r"must be setuid root", "GPU Monitor was started without the right to ask for a password", [
        "It was started inside of another program that forbids this, for example in the terminal of a code editor. "
        "Start it from your menu.",
    ]),
    (r"Could not get lock|Unable to acquire", "another installation is running", [
        "Your system is installing its own updates, often shortly after the start. Wait a few minutes, and try it "
        "again.",
        "A program for installing software is open. Close it, and try it again.",
    ]),
    (r"dpkg was interrupted", "an earlier installation wasn't finished", [
        "The computer was switched off during an installation. \"sudo dpkg --configure -a\" in a terminal finishes it.",
    ]),
    (r"[Uu]nmet dependencies|held broken|satisfy dependencies", "your system can't install a package that it needs", [
        "An earlier installation is incomplete. \"sudo apt --fix-broken install\" in a terminal repairs it.",
        "Your system needs its own updates first, or it is too old for the new version. Install all updates, and try "
        "it again.",
    ]),
    (r"remove is disabled", "another program would have to be removed for it", [
        "The new version doesn't fit to a program that you have installed. Install the updates of your system, and try "
        "it again.",
    ]),
    (r"Failed to fetch|Unable to fetch", "a package that it needs can't be downloaded", [
        "The list of packages on your computer is too old. Run \"sudo apt update\" in a terminal, and try it again.",
        "There is no connection to the internet. Check if your browser can open a page.",
    ]),
    (r"were downgraded", "you already have a newer version", [
        "The newer version was installed by hand. Nothing needs to be done.",
    ]),
    (r"update script has ended", "the installation has stopped", [
        "Another package on your computer has a problem. Install the updates of your system, and try it again.",
        "Something unusual has happened. Download the new version in your browser, and install it in a terminal with "
        "\"sudo apt install ./FILE\". Then you can see everything that apt says.",
    ]),

    # --- a crash. Only crash_report.py can show these, because GPU Monitor itself is gone
    (r"SIGKILL", "another program or Linux itself has ended it", [
        "The memory of the computer was full. Then Linux ends a program to save the others. Close programs that need "
        "a lot of memory.",
        "Somebody has ended it, for example in the system monitor. Then everything is fine.",
    ]),
    (r"platform plugin|connect to display", "Qt can't open a window here", [
        "There is no desktop, for example because you are connected over SSH. Start GPU Monitor on the desktop.",
        "A library is missing. \"sudo apt install libxcb-cursor0\" in a terminal installs it.",
    ]),
    (r"Crash: .*\npynvml\.py", "the NVIDIA driver has crashed or didn't answer", [
        "The driver was updated while the computer was running. Restart the computer.",
        "This version of the driver has a mistake. Install another version.",
    ]),
    (r"Crash: ", "Qt or another library has crashed", [
        "The library was updated while GPU Monitor was running. Start it again.",
        "The library or your desktop has a mistake. Install the updates of your system.",
    ]),
    (r"^Exit code", "something that it needs has stopped working", [
        "Your system is installing updates right now. Wait a few minutes, and start GPU Monitor again.",
        "Your desktop has crashed or was restarted, and every window was closed. Start GPU Monitor again.",
        INSTALL_AGAIN,
    ]),

    # --- the files of the program
    (r"(Import|ModuleNotFound)Error: .*(PyQt6|Qt_6|libQt6)", "the library PyQt6 is missing or damaged", [
        "It isn't installed, or a part of it is missing. \"sudo apt install --reinstall python3-pyqt6\" in a terminal "
        "installs it.",
        "Somebody has installed a second PyQt6 with pip, and the two don't fit together. Remove the one from pip.",
        "GPU Monitor was started with another Python, for example in a virtual environment. Start it from your menu.",
    ]),
    (r"(Import|ModuleNotFound|Syntax|Indentation)Error", "one of its files is missing or damaged", [INSTALL_AGAIN]),
    (r"\[Errno (17|20|21)\]", "a file has the name of a folder, or the other way round", [
        "GPU Monitor needs this name itself. You can see it in the exact error. Rename the file or the folder.",
    ]),
    (r"\[Errno 2\]", "a file or a folder is missing", [
        "It was deleted or moved, for example by a cleaning program. Close GPU Monitor and start it again.",
        INSTALL_AGAIN,
    ]),

    # --- everything that we don't know. It always fits, so it has to be the last one
    (r"", "something unexpected has happened", [
        "There is a mistake in GPU Monitor. Look for a newer version in the menu Updates.",
        "An update of the NVIDIA driver, of Qt or of Python has changed something that GPU Monitor needs.",
    ]),
]
