from __future__ import annotations
import hashlib
import hmac
import pathlib
import shutil
import sqlite3
from typing import Dict, Set

ROLE_PERMISSIONS: Dict[str, Set[str]] = {
    "admin": {"manage_competitions", "manage_athletes", "register", "record_result", "backup", "read_protocols"},
    "chief_judge": {"record_result", "read_protocols"},
    "secretary": {"manage_athletes", "register", "read_protocols"},
    "viewer": {"read_protocols"},
}


def check_permission(role: str, action: str) -> None:
    allowed = ROLE_PERMISSIONS.get(role, set())
    if action not in allowed:
        raise PermissionError(f"Роль '{role}' не имеет права на операцию '{action}'")


def sign_protocol_record(reg_id: int, score_value: float, judge_name: str, secret_key: str = "arenascore-2026") -> str:
    payload = f"{reg_id}|{score_value:.3f}|{judge_name}".encode("utf-8")
    return hmac.new(secret_key.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def verify_protocol_record(reg_id: int, score_value: float, judge_name: str, expected_hash: str, secret_key: str = "arenascore-2026") -> bool:
    actual = sign_protocol_record(reg_id, score_value, judge_name, secret_key)
    return hmac.compare_digest(actual, expected_hash)


def backup_database(source_path: pathlib.Path, backup_path: pathlib.Path) -> str:
    backup_path.parent.mkdir(parents=True, exist_ok=True)
    src = sqlite3.connect(str(source_path))
    dst = sqlite3.connect(str(backup_path))
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    digest = hashlib.sha256(backup_path.read_bytes()).hexdigest()
    return digest
