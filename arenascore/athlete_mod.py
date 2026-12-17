from __future__ import annotations
import sqlite3
from typing import Any, Dict, List, Optional
from .security_mod import check_permission


def create_team(
    conn: sqlite3.Connection,
    team_code: str,
    title: str,
    region: str,
    coach_name: str,
    actor_role: str = "secretary",
) -> int:
    check_permission(actor_role, "manage_athletes")
    cur = conn.execute(
        "INSERT INTO teams(team_code, title, region, coach_name) VALUES (?, ?, ?, ?)",
        (team_code, title, region, coach_name),
    )
    conn.commit()
    return int(cur.lastrowid)


def register_athlete(
    conn: sqlite3.Connection,
    license_no: str,
    full_name: str,
    birth_year: int,
    gender: str,
    sport_rank: str,
    team_id: Optional[int] = None,
    medical_valid: int = 1,
    actor_role: str = "secretary",
) -> int:
    check_permission(actor_role, "manage_athletes")
    cur = conn.execute(
        """INSERT INTO athletes(license_no, full_name, birth_year, gender, sport_rank, team_id, medical_valid)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (license_no, full_name, birth_year, gender, sport_rank, team_id, medical_valid),
    )
    conn.commit()
    return int(cur.lastrowid)


def register_for_discipline(
    conn: sqlite3.Connection,
    discipline_id: int,
    athlete_id: int,
    bib_number: int,
    actor_role: str = "secretary",
) -> int:
    check_permission(actor_role, "register")
    cur = conn.execute(
        "INSERT INTO registrations(discipline_id, athlete_id, bib_number) VALUES (?, ?, ?)",
        (discipline_id, athlete_id, bib_number),
    )
    conn.commit()
    return int(cur.lastrowid)


def get_team_summary(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = conn.execute("SELECT * FROM v_team_medal_summary ORDER BY finished_results DESC, team_id").fetchall()
    return [dict(r) for r in rows]
