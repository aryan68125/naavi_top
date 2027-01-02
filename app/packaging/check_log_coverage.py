# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

# Stops the build if one of our functions has no @logged or @logged_routine
import ast
import sys
from pathlib import Path

APP_FOLDER = Path(__file__).resolve().parent.parent
NOT_CHECKED = ("build", "packaging", "third_party", "log_keeping")
NO_OWN_LINE = {"show_error", "show_routine_error", "show_last_error"}  # they write into the line of the failed function

all_functions, missing = 0, []
for file in sorted(APP_FOLDER.rglob("*.py")):
    path = file.relative_to(APP_FOLDER)
    if path.parts[0] in NOT_CHECKED:
        continue
    for function in ast.walk(ast.parse(file.read_text())):
        if isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)) and function.name not in NO_OWN_LINE:
            all_functions += 1
            if not {"logged", "logged_routine"} & {getattr(mark, "id", "") for mark in function.decorator_list}:
                missing.append(f"{path}:{function.lineno} {function.name}")
print(f"{all_functions - len(missing)} of {all_functions} functions write into the log")
if missing:
    sys.exit("No @logged or @logged_routine:\n" + "\n".join(missing))
