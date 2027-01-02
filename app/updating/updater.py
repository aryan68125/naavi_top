# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

import json
import re
import subprocess
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path
from shutil import which
from tempfile import TemporaryFile
from urllib.request import Request, urlopen

from data_models.release_data_model import Release
from log_keeping.call_log import log_now, logged, step
from version import VERSION

NEWEST_RELEASE = "https://api.github.com/repos/aryan68125/naavi_top/releases/latest"  # for programs
RELEASE_PAGE = "https://github.com/aryan68125/naavi_top/releases/latest"  # for people
PACKAGE_NAME = re.compile(r"gpu-monitor_(\d+(?:\.\d+)*)_all\.deb")  # build_deb.sh creates names like this
INSTALL_FOLDER = Path("/usr/share/gpu-monitor")
SECONDS_TO_WAIT = 10  # for an answer from GitHub
UPDATE_SCRIPT = "/usr/libexec/gpu-monitor-update"  # runs with admin rights. In the project, it is in packaging/
CANCELLED = 126  # pkexec: the user has closed the password window


# The texts are for the section "Exact error". The sentences for the user are in error_handling/known_errors.py
class UpdateError(Exception):
    pass


# "1.10.0" -> (1, 10, 0). As a text, "1.10.0" would be smaller than "1.9.0"
@logged
def version_numbers(version : str) -> tuple[int, ...]:
    return tuple(int(number) for number in version.split("."))


@logged
def download(url : str) -> bytes:
    step(url)
    request = Request(url, headers={"User-Agent": f"gpu-monitor/{VERSION}"})  # GitHub wants to know who is asking
    try:
        with urlopen(request, timeout=SECONDS_TO_WAIT) as answer:
            return answer.read()
    except (OSError, HTTPException) as e:
        raise UpdateError("GitHub can't be reached") from e


# Asks GitHub for the newest release. None = there is nothing newer than this program
@logged
def find_update() -> Release | None:
    try:
        for file in json.loads(download(NEWEST_RELEASE))["assets"]:
            name = PACKAGE_NAME.fullmatch(file["name"])
            if name and file["digest"]:  # GitHub has no checksum while the file is still being uploaded
                release = Release(name[1], file["browser_download_url"], file["digest"].removeprefix("sha256:"))
                step(f"the newest version is {release.version}, this is {VERSION}")
                return release if version_numbers(release.version) > version_numbers(VERSION) else None
    except (ValueError, KeyError, TypeError) as e:
        raise UpdateError("The answer from GitHub can't be read") from e
    raise UpdateError("The newest release on GitHub has no package")


# Only an installed program can replace itself. A copy from git can't, and neither can a system without pkexec
@logged
def can_install() -> bool:
    return Path(__file__).is_relative_to(INSTALL_FOLDER) and which("pkexec") is not None


# Downloads the package, checks it and installs it. False = the user has cancelled
@logged
def install_update(release : Release) -> bool:
    log_now(f"version {release.version} will be installed")
    package = download(release.package_url)
    if sha256(package).hexdigest() != release.checksum:
        raise UpdateError("The downloaded file has the wrong checksum")
    with TemporaryFile("w+") as log:
        # pkexec lets the system ask for the password. The script has its own session and writes into a file and not
        # into a pipe. So it can finish its work, even if this program crashes
        exit_code = subprocess.run(["pkexec", UPDATE_SCRIPT, release.checksum], input=package,
                                   stdout=log, stderr=log, start_new_session=True).returncode
        step(f"the update script ended with the exit code {exit_code}")
        if exit_code not in (0, CANCELLED):
            log.seek(0)
            raise UpdateError(f"The update script has ended with the exit code {exit_code}\n{log.read()[-600:]}")
    return exit_code == 0
