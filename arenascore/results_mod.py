from __future__ import annotations
import sqlite3
from typing import Any, Dict, List
from .security_mod import check_permission, sign_protocol_record, verify_protocol_record


def record_result(
    conn: sqlite3.Connection,
    reg_id: int,
    score_value: float,
    judge_name: str,
    attempt_no: int = 1,
    is_valid: int = 1,
    actor_role: str = "chief_judge",
) -> int:
    check_permission(actor_role, "record_result")
    p_hash = sign_protocol_record(reg_id, score_value, judge_name)
    cur = conn.execute(
        """INSERT INTO results(reg_id, attempt_no, score_value, is_valid, judge_name, protocol_hash)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (reg_id, attempt_no, score_value, is_valid, judge_name, p_hash),
    )
    conn.commit()
    return int(cur.lastrowid)


def get_discipline_protocol(conn: sqlite3.Connection, discipline_id: int) -> List[Dict[str, Any]]:
    d_row = conn.execute("SELECT sort_order FROM disciplines WHERE discipline_id = ?", (discipline_id,)).fetchone()
    if not d_row:
        raise ValueError(f"Дисциплина {discipline_id} не найдена")
    order_dir = "ASC" if d_row["sort_order"] == "ASC" else "DESC"
    rows = conn.execute(
        f"""SELECT * FROM v_discipline_standings
           WHERE discipline_id = ?
           ORDER BY score_value {order_dir}, bib_number ASC""",
        (discipline_id,),
    ).fetchall()
    ranked: List[Dict[str, Any]] = []
    for idx, row in enumerate(rows, start=1):
        item = dict(row)
        item["place"] = idx
        ranked.append(item)
    return ranked


def audit_protocol_integrity(conn: sqlite3.Connection) -> Dict[str, Any]:
    rows = conn.execute("SELECT result_id, reg_id, score_value, judge_name, protocol_hash FROM results").fetchall()
    tampered: List[int] = []
    for r in rows:
        if not verify_protocol_record(r["reg_id"], r["score_value"], r["judge_name"], r["protocol_hash"]):
            tampered.append(int(r["result_id"]))
    return {"checked": len(rows), "tampered_ids": tampered, "is_intact": len(tampered) == 0}
