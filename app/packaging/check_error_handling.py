# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

# Stops the build if Qt or a second thread can call one of our functions that has no "try" of its own
import ast
import sys
from pathlib import Path

from PyQt6 import QtCore, QtWidgets

APP_FOLDER = Path(__file__).resolve().parent.parent
NOT_CHECKED = ("build", "packaging", "third_party", "log_keeping")


# "self.check" and "check" -> "check"
def name_of(part) -> str:
    return getattr(part, "attr", getattr(part, "id", ""))


# The functions that somebody else calls later: everything inside of a connect(...), and everything like "self.run" that
# is given to another function, for example in Thread(target=self.run)
def functions_for_others(tree) -> set[str]:
    names = set()
    for call in ast.walk(tree):
        if isinstance(call, ast.Call):
            values = [*call.args, *(keyword.value for keyword in call.keywords)]
            if name_of(call.func) == "connect":
                names |= {name_of(part) for value in values for part in ast.walk(value)}
            else:
                names |= {value.attr for value in values if isinstance(value, ast.Attribute)}
    return names


# The methods of Qt that this class replaces by its own, for example paintEvent
def methods_of_qt(class_node) -> set[str]:
    parents = [getattr(QtWidgets, name_of(base), getattr(QtCore, name_of(base), object)) for base in class_node.bases]
    return {name for parent in parents for name in dir(parent)} - set(dir(object))


trees = {}
for file in sorted(APP_FOLDER.rglob("*.py")):
    path = file.relative_to(APP_FOLDER)
    if path.parts[0] not in NOT_CHECKED:
        trees[path] = ast.parse(file.read_text())
for_others = set().union(*(functions_for_others(tree) for tree in trees.values()))

all_functions, missing = 0, []
for path, tree in trees.items():
    for place in ast.walk(tree):
        if not isinstance(place, (ast.Module, ast.ClassDef)):
            continue
        names = for_others | methods_of_qt(place) if isinstance(place, ast.ClassDef) else for_others
        for function in place.body:
            if isinstance(function, ast.FunctionDef) and function.name in names:
                all_functions += 1
                if not any(isinstance(line, ast.Try) for line in function.body):
                    missing.append(f"{path}:{function.lineno} {function.name}")
print(f"{all_functions - len(missing)} of {all_functions} functions that Qt calls handle their own errors")
if missing:
    sys.exit('No "try":\n' + "\n".join(missing))
