# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

import re
from pathlib import Path
from platform import platform, python_version
from traceback import extract_tb, format_exception

from data_models.error_data_model import ErrorReport
from error_handling.known_errors import KNOWN_ERRORS
from log_keeping.call_log import log_error, logged_routine
from version import VERSION

APP_FOLDER = Path(__file__).resolve().parent.parent
NOT_OUR_CODE = ("third_party", "log_keeping/call_log.py")


# what = the first half of the message, for example "The history can't be drawn".
# what_now = what happens next, for example "It tries again every second."
@logged_routine
def explain(error : BaseException, what : str, what_now : str = "") -> ErrorReport:
    try:
        errors = [error, error.__cause__] if error.__cause__ else [error]  # the second one is the reason for the first
        exact_error = "\n".join(f"{type(e).__name__}: {e}".removesuffix(": ") for e in errors)
        return create_report(exact_error, find_place(errors[-1]), "".join(format_exception(error)), what, what_now)
    except Exception as e:  # for example a typing error in known_errors.py. It must not hide the real error
        log_error(e)
        causes = ["There is a mistake in GPU Monitor."]
        return ErrorReport(f"{what}. {what_now}".strip(), f"{error!r}\n{e!r}", "", causes)


# Looks for the error in the table of known errors, and builds the message: "{what}, because {why}. {what_now}"
@logged_routine
def create_report(exact_error : str, place : str, details : str, what : str, what_now : str) -> ErrorReport:
    text = f"{exact_error}\n{place}"
    why, causes = next((why, causes) for look_for, why, causes in KNOWN_ERRORS if re.search(look_for, text))
    details = f"GPU Monitor {VERSION}, Python {python_version()}, {platform()}\n{details}"
    return ErrorReport(f"{what}, because {why}. {what_now}".strip(), exact_error, place, causes, details)


# The last of our own functions on the way to the error. What comes after it is code from Python, Qt or NVIDIA
@logged_routine
def find_place(error : BaseException) -> str:
    for step in reversed(extract_tb(error.__traceback__)):
        file = Path(step.filename)
        if file.is_relative_to(APP_FOLDER) and not str(file.relative_to(APP_FOLDER)).startswith(NOT_OUR_CODE):
            return f"{file.name}, line {step.lineno}, in {step.name}"
    return ""
