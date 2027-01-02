# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

import logging
import os
import sys
from functools import wraps
from pathlib import Path
from threading import local
from time import monotonic

LOG = logging.getLogger("gpu-monitor")
# GPU_MONITOR_LOG=all writes a line for every single call, for a short hunt after a bug. The file grows very fast
SECONDS_BETWEEN_ROUTINE_LINES = 0 if os.environ.get("GPU_MONITOR_LOG") == "all" else 60
MOST_OPERATIONS = 12  # different ones, in one line
MOST_PROBLEMS = 100  # different ones, that one function remembers
LONGEST_RESULT = 150  # letters
KINDS = {logging.DEBUG: "Success", logging.INFO: "Success", logging.WARNING: "Warning", logging.ERROR: "Error"}


# What a function has done: in one call, or in several calls that ended in the same way
class Report():
    def __init__(self, level : int):
        self.level = level
        self.problem = None  # the text of a warning or an error
        self.error = None  # the error itself, if its details have to be written
        self.operations = {}  # {text: how often}
        self.result = None  # of the last call
        self.calls = 1
        self.seconds = 0

    def add_operation(self, text : str, times : int = 1):
        if text in self.operations or len(self.operations) < MOST_OPERATIONS:
            self.operations[text] = self.operations.get(text, 0) + times

    def add_problem(self, level : int, text : str):
        self.level = max(self.level, level)
        self.problem = text

    # The details are only written once, where the error has happened
    def add_error(self, error : Exception):
        self.add_problem(logging.ERROR, f"{type(error).__name__}: {error}")
        if not hasattr(error, "is_in_log"):
            self.error, error.is_in_log = error, True

    def add_call(self, call : "Report"):
        self.calls += 1
        self.seconds += call.seconds
        self.result = call.result
        for text, times in call.operations.items():
            self.add_operation(text, times)

    # For example: Success: finished (60 calls, 0.4 ms each)
    def message(self) -> str:
        duration = f"{1000 * self.seconds / self.calls:,.1f} ms"
        if self.calls > 1:
            duration = f"{self.calls:,} calls, {duration} each"
        return f"{KINDS[self.level]}: {self.problem or 'finished'} ({duration})"

    def operations_text(self) -> str:
        texts = [text if times == 1 else f"{text} x{times:,}" for text, times in self.operations.items()]
        if self.result is not None:
            result = repr(self.result)[:LONGEST_RESULT]
            if " object at 0x" in result:  # it has no readable text, for example a layout of Qt. So we show its type
                result = type(self.result).__name__
            texts.append(f"returned {result}")
        return "; ".join(texts) or "-"


# Decides when a function gets a line in the log, and writes it
class FunctionLog():
    def __init__(self, function, level : int, seconds_between_lines : int):
        self.file = Path(function.__code__.co_filename).name
        self.full_name = function.__qualname__  # for example GpuReader.read_info
        self.level = level
        self.seconds_between_lines = seconds_between_lines
        # Both belong to a problem, and None is "no problem". So a new problem gets its line at once, and the same
        # problem again is only counted
        self.waiting = {}  # {problem: the report about the calls that have no line yet}
        self.next_line = {}  # {problem: the time}

    def finish_call(self, call : Report, caller):
        report = self.waiting.pop(call.problem, call)
        if report is not call:
            report.add_call(call)
        if monotonic() < self.next_line.get(call.problem, 0):
            self.waiting[call.problem] = report
            return
        if len(self.next_line) > MOST_PROBLEMS:
            self.next_line.clear()
        self.next_line[call.problem] = monotonic() + self.seconds_between_lines
        self.write_line(report.level, report.message(), caller, report.operations_text(), call.error)

    # message | file that calls:line -> file of the function | class | function | operations
    def write_line(self, level : int, message : str, caller, operations : str, error : Exception | None = None):
        # no caller = Qt has called the function directly, for example while the program ends
        called_in = f"{Path(caller.f_code.co_filename).name}:{caller.f_lineno}" if caller else "Qt"
        class_name, _, function_name = self.full_name.rpartition(".")
        columns = (message, f"{called_in} -> {self.file}", class_name or "-", function_name, operations)
        # A program on the GPU can have any name. So a "|" must not look like a new column, and a line break must not
        # look like a new entry
        line = " | ".join(column.replace("|", "/") for column in columns)
        LOG.log(level, "%s", "".join(letter if letter.isprintable() else " " for letter in line), exc_info=error)


# The function that is running right now. Every thread has its own
class Running(local):
    log = None
    call = None


running = Running()


def add_log(function, level : int, seconds_between_lines : int):
    log = FunctionLog(function, level, seconds_between_lines)

    @wraps(function)
    def with_log(*args, **kwargs):
        outer_log, outer_call = running.log, running.call
        call = Report(log.level)
        running.log, running.call = log, call
        start = monotonic()
        try:
            call.result = function(*args, **kwargs)
            return call.result
        except Exception as e:
            call.add_error(e)
            raise
        finally:
            call.seconds = monotonic() - start
            try:
                log.finish_call(call, sys._getframe().f_back)
            except Exception as e:  # a mistake in the log must not stop the program
                LOG.error(f"Error: no line for {log.full_name}: {e!r} | - -> call_log.py | - | with_log | -")
            call.error = None  # an error remembers the functions around it, and with them for example an open QPainter
            running.log, running.call = outer_log, outer_call
            if outer_call:
                outer_call.add_operation(f"{log.full_name}()")
    return with_log


# For functions that run because something has happened, for example a click. Every call gets a line.
# Connect a click with "lambda: self.check()" and not with "self.check". Qt sends an argument with every click. PyQt
# notices if a function doesn't take it, but it can't look through with_log
def logged(function):
    return add_log(function, logging.INFO, 0)


# For functions that run every second or more often. They get one line per minute, with the number of calls
def logged_routine(function):
    return add_log(function, logging.DEBUG, SECONDS_BETWEEN_ROUTINE_LINES)


# The next four are for the inside of a function with @logged or @logged_routine

# Something that the function has done. It goes to the end of the line
def step(text : str):
    if running.call:
        running.call.add_operation(text)


# The function goes on, but something is not right. Its line becomes a warning
def warn(text : str):
    if running.call:
        running.call.add_problem(logging.WARNING, text)


# The function has handled an error itself and goes on. Its line becomes an error, with the details from Python
def log_error(error : Exception):
    if running.call:
        running.call.add_error(error)


# Writes a line at once, for a function that doesn't come back for a long time.
# 2 = back over log_now and the function to with_log. In front of it is the place where the function was called
def log_now(text : str):
    if running.call:
        running.log.write_line(logging.INFO, f"Info: {text}", sys._getframe(2).f_back, running.call.operations_text())
