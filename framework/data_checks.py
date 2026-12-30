"""SQL data checks. Each file in data_checks/ selects the rows that break one rule."""

import sqlite3
from pathlib import Path
from typing import Dict, List

CHECKS_DIR = Path(__file__).resolve().parent.parent / "data_checks"
CHECK_NAMES = sorted(path.stem for path in CHECKS_DIR.glob("*.sql"))


def query(database: Path, sql: str) -> List[Dict]:
    connection = sqlite3.connect(database)
    connection.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in connection.execute(sql)]
    finally:
        connection.close()


def execute(database: Path, sql: str) -> int:
    """Run one write statement and return how many rows it changed."""
    connection = sqlite3.connect(database)
    try:
        with connection:
            return connection.execute(sql).rowcount
    finally:
        connection.close()


def violations(database: Path, check: str) -> List[Dict]:
    return query(database, (CHECKS_DIR / f"{check}.sql").read_text())
