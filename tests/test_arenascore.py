from __future__ import annotations
import pathlib
import sqlite3
import pytest
from arenascore.db import get_connection, init_db
from arenascore.seed import seed_demo_data
from arenascore.competition_mod import create_competition, get_competition_readiness
from arenascore.athlete_mod import register_for_discipline, get_team_summary
from arenascore.results_mod import record_result, get_discipline_protocol, audit_protocol_integrity
from arenascore.security_mod import backup_database, check_permission


@pytest.fixture
def db():
    conn = get_connection(":memory:")
    init_db(conn)
    ids = seed_demo_data(conn)
    return conn, ids


def test_01_schema_tables_created(db):
    conn, _ = db
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for expected in ("competitions", "disciplines", "teams", "athletes", "registrations", "results", "audit_log"):
        assert expected in tables


def test_02_indexes_and_views_created(db):
    conn, _ = db
    indexes = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='index'")}
    views = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='view'")}
    assert "idx_regs_discipline" in indexes
    assert "idx_results_score" in indexes
    assert {"v_discipline_standings", "v_team_medal_summary", "v_competition_readiness"}.issubset(views)


def test_03_protocol_asc_sorting_run100m(db):
    conn, ids = db
    proto = get_discipline_protocol(conn, ids["d_100m"])
    assert len(proto) == 4
    assert proto[0]["full_name"] == "Волков Артем Игоревич"
    assert proto[0]["score_value"] == 10.82
    assert proto[1]["full_name"] == "Белов Никита Сергеевич"
    assert proto[1]["place"] == 2


def test_04_protocol_desc_sorting_long_jump(db):
    conn, ids = db
    proto = get_discipline_protocol(conn, ids["d_jump"])
    assert len(proto) == 2
    assert proto[0]["full_name"] == "Титов Егор Андреевич"
    assert proto[0]["score_value"] == 7.68


def test_05_medical_clearance_trigger_blocks_registration(db):
    conn, ids = db
    with pytest.raises(sqlite3.IntegrityError):
        register_for_discipline(conn, ids["d_100m"], ids["a6"], 199)


def test_06_duplicate_athlete_in_discipline_rejected(db):
    conn, ids = db
    with pytest.raises(sqlite3.IntegrityError):
        register_for_discipline(conn, ids["d_100m"], ids["a1"], 150)


def test_07_duplicate_bib_in_discipline_rejected(db):
    conn, ids = db
    with pytest.raises(sqlite3.IntegrityError):
        register_for_discipline(conn, ids["d_100m"], ids["a5"], 101)


def test_08_audit_log_records_registrations_and_results(db):
    conn, _ = db
    reg_logs = conn.execute("SELECT COUNT(*) FROM audit_log WHERE action_type='REGISTER'").fetchone()[0]
    res_logs = conn.execute("SELECT COUNT(*) FROM audit_log WHERE action_type='RECORD_RESULT'").fetchone()[0]
    assert reg_logs == 7
    assert res_logs == 6


def test_09_protocol_hmac_integrity_valid(db):
    conn, _ = db
    report = audit_protocol_integrity(conn)
    assert report["checked"] == 6
    assert report["is_intact"] is True
    assert report["tampered_ids"] == []


def test_10_protocol_hmac_detects_tampering(db):
    conn, _ = db
    conn.execute("UPDATE results SET score_value = 9.50 WHERE result_id = 1")
    conn.commit()
    report = audit_protocol_integrity(conn)
    assert report["is_intact"] is False
    assert 1 in report["tampered_ids"]


def test_11_rbac_viewer_cannot_record_result(db):
    conn, ids = db
    with pytest.raises(PermissionError):
        record_result(conn, ids["r7"], 26.40, "Судья", actor_role="viewer")


def test_12_rbac_secretary_cannot_create_competition(db):
    conn, _ = db
    with pytest.raises(PermissionError):
        create_competition(conn, "ERR-01", "Тест", "Бег", "Стадион", "2026-07-01", "2026-07-02", actor_role="secretary")


def test_13_date_validation_rejects_inverted_dates(db):
    conn, _ = db
    with pytest.raises(ValueError):
        create_competition(conn, "ERR-02", "Тест", "Бег", "Стадион", "2026-07-10", "2026-07-01", actor_role="admin")


def test_14_restrict_prevents_deleting_registered_athlete(db):
    conn, ids = db
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM athletes WHERE athlete_id = ?", (ids["a1"],))


def test_15_set_null_preserves_athlete_on_team_delete(db):
    conn, ids = db
    conn.execute("DELETE FROM teams WHERE team_id = ?", (ids["t2"],))
    conn.commit()
    row = conn.execute("SELECT team_id FROM athletes WHERE athlete_id = ?", (ids["a2"],)).fetchone()
    assert row["team_id"] is None


def test_16_team_summary_view_counts(db):
    conn, _ = db
    summary = get_team_summary(conn)
    assert len(summary) == 3
    by_code = {s["team_code"]: s for s in summary}
    assert by_code["TM-MSK"]["athletes_count"] == 2
    assert by_code["TM-MSK"]["finished_results"] == 4


def test_17_competition_readiness_view(db):
    conn, _ = db
    readiness = get_competition_readiness(conn)
    assert readiness[0]["comp_code"] == "MSK-ATH-2026"
    assert readiness[0]["confirmed_entries"] == 6
    assert readiness[0]["recorded_results"] == 6


def test_18_online_backup_and_sha256(tmp_path):
    src = tmp_path / "arena_live.db"
    bak = tmp_path / "backups" / "arena_backup.db"
    conn = get_connection(src)
    init_db(conn)
    seed_demo_data(conn)
    conn.close()
    digest = backup_database(src, bak)
    assert len(digest) == 64
    check_conn = get_connection(bak)
    cnt = check_conn.execute("SELECT COUNT(*) FROM results").fetchone()[0]
    check_conn.close()
    assert cnt == 6
