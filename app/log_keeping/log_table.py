# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

DAYS_TO_KEEP = 7
LOG_NAME = "%Y-%m-%d_logs.log"  # the name of a log file, for example 2027-01-01_logs.log
TABLE_NAME = "log_files.db"  # in the same folder as the log files
SECONDS_TO_WAIT = 2  # if another GPU Monitor is writing into the table

# The dates are texts like 2027-01-01. In this form, a comparison of two texts is a comparison of two dates
CREATE_TABLE = """
    CREATE TABLE IF NOT EXISTS log_files (
        name TEXT PRIMARY KEY,
        log_date TEXT NOT NULL,
        delete_after TEXT NOT NULL,  -- the last day of this file
        size INTEGER NOT NULL        -- in bytes, when the table was updated
    )
"""
SAVE_FILE = """
    INSERT INTO log_files VALUES (?, ?, ?, ?)
    ON CONFLICT (name) DO UPDATE SET size = excluded.size
"""


# The log files in this folder, with their days. Every other file is left alone
def find_log_files(folder : Path) -> dict[Path, date]:
    files = {}
    for file in folder.glob("*_logs.log"):
        try:
            files[file] = datetime.strptime(file.name, LOG_NAME).date()
        except ValueError:  # the name has no date, so it is not our file
            continue
    return files


# SQLite can't delete anything on its own, so the program calls this at every start and after midnight.
# Returns the names of the files that were deleted
def update_log_table(folder : Path, today : date) -> list[str]:
    with closing(sqlite3.connect(folder / TABLE_NAME, timeout=SECONDS_TO_WAIT)) as database, database:
        database.execute(CREATE_TABLE)
        files = find_log_files(folder)
        for file, day in files.items():
            delete_after = day + timedelta(days=DAYS_TO_KEEP)
            database.execute(SAVE_FILE, (file.name, str(day), str(delete_after), file.stat().st_size))
        rows = database.execute("SELECT name FROM log_files WHERE delete_after < ?", (str(today),))
        old_names = {name for name, in rows}
        # first the file and then its row. If the program stops in between, the next start finds the row and goes on
        deleted = [file.name for file in files if file.name in old_names]
        for name in deleted:
            (folder / name).unlink(missing_ok=True)
        # now every row without a file can go too, also if somebody has deleted the file by hand
        for name, in database.execute("SELECT name FROM log_files").fetchall():
            if not (folder / name).exists():
                database.execute("DELETE FROM log_files WHERE name = ?", (name,))
    return sorted(deleted)
