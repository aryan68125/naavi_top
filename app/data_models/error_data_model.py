# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from dataclasses import dataclass
from pathlib import Path

from log_keeping.call_log import logged


# Everything that the user gets to know about one error
@dataclass
class ErrorReport():
    message : str         # what has happened, in words for everybody
    exact_error : str     # for example "NVMLError_GpuIsLost: GPU is lost"
    place : str           # the file, the line and the function
    causes : list[str]    # why it can have happened. The most likely one comes first
    details : str = ""    # the way through the code to the error. Only the button "Copy Details" uses it

    # For the clipboard, the terminal and for windows without Qt
    @logged
    def as_text(self, with_details : bool = False) -> str:
        causes = "\n".join(f"- {cause}" for cause in self.causes)
        exact_error = f"{self.exact_error}\n{self.place}".strip()
        text = f"{self.message}\n\nExact error:\n{exact_error}\n\nPossible causes:\n{causes}"
        if with_details:
            text += f"\n\nDetails:\n{self.details}"
        return text.replace(str(Path.home()), "~")  # the name of the user is nobody's business
