from __future__ import annotations
import pathlib
import sqlite3
from typing import Optional

SCHEMA_PATH = pathlib.Path(__file__).resolve().parent.parent / "sql" / "schema.sql"


def get_connection(db_path: str | pathlib.Path = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def init_db(conn: sqlite3.Connection, schema_path: Optional[pathlib.Path] = None) -> None:
    sql_file = schema_path or SCHEMA_PATH
    conn.executescript(sql_file.read_text(encoding="utf-8"))
    conn.commit()
