# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from dataclasses import dataclass


# A version of this program that can be downloaded from GitHub
@dataclass
class Release():
    version : str       # for example "1.3.0"
    package_url : str   # the address of the .deb file
    checksum : str      # SHA-256, the fingerprint of the .deb file
