from __future__ import annotations
import sqlite3
from typing import Any, Dict, List
from .security_mod import check_permission


def create_competition(
    conn: sqlite3.Connection,
    comp_code: str,
    title: str,
    sport_kind: str,
    venue: str,
    start_date: str,
    end_date: str,
    status: str = "scheduled",
    actor_role: str = "admin",
) -> int:
    check_permission(actor_role, "manage_competitions")
    if end_date < start_date:
        raise ValueError("Дата окончания не может быть раньше даты начала")
    cur = conn.execute(
        """INSERT INTO competitions(comp_code, title, sport_kind, venue, start_date, end_date, status)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (comp_code, title, sport_kind, venue, start_date, end_date, status),
    )
    conn.commit()
    return int(cur.lastrowid)


def add_discipline(
    conn: sqlite3.Connection,
    competition_id: int,
    disc_code: str,
    title: str,
    measure_unit: str,
    sort_order: str,
    max_entries: int = 64,
    actor_role: str = "admin",
) -> int:
    check_permission(actor_role, "manage_competitions")
    cur = conn.execute(
        """INSERT INTO disciplines(competition_id, disc_code, title, measure_unit, sort_order, max_entries)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (competition_id, disc_code, title, measure_unit, sort_order, max_entries),
    )
    conn.commit()
    return int(cur.lastrowid)


def get_competition_readiness(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = conn.execute("SELECT * FROM v_competition_readiness ORDER BY competition_id").fetchall()
    return [dict(r) for r in rows]
