from __future__ import annotations
import sqlite3
from typing import Dict
from .competition_mod import create_competition, add_discipline
from .athlete_mod import create_team, register_athlete, register_for_discipline
from .results_mod import record_result


def seed_demo_data(conn: sqlite3.Connection) -> Dict[str, int]:
    c1 = create_competition(
        conn, "MSK-ATH-2026", "Первенство Москвы по легкой атлетике", "Легкая атлетика",
        "СК «Лужники», Москва", "2026-06-10", "2026-06-12", status="active"
    )
    c2 = create_competition(
        conn, "VTE-SWM-2026", "Универсиада по плаванию МУИВ", "Плавание",
        "Бассейн «Олимп», Москва", "2026-06-15", "2026-06-16", status="scheduled"
    )

    d_100m = add_discipline(conn, c1, "RUN100M", "Бег 100 м (мужчины)", "seconds", "ASC", 32)
    d_jump = add_discipline(conn, c1, "LJUMP", "Прыжок в длину", "meters", "DESC", 24)
    d_swim = add_discipline(conn, c2, "FREE50", "Вольный стиль 50 м", "seconds", "ASC", 32)

    t1 = create_team(conn, "TM-MSK", "Сборная Москвы «Север»", "Москва", "Орлов В. П.")
    t2 = create_team(conn, "TM-MO", "СК «Подмосковье»", "Московская область", "Громов Д. А.")
    t3 = create_team(conn, "TM-VTE", "Сборная колледжа МУИВ", "Москва", "Соколов И. Е.")

    a1 = register_athlete(conn, "RUS-2026-0101", "Волков Артем Игоревич", 2006, "M", "КМС", t1, 1)
    a2 = register_athlete(conn, "RUS-2026-0102", "Морозов Даниил Олегович", 2005, "M", "I", t2, 1)
    a3 = register_athlete(conn, "RUS-2026-0103", "Белов Никита Сергеевич", 2007, "M", "I", t3, 1)
    a4 = register_athlete(conn, "RUS-2026-0104", "Титов Егор Андреевич", 2006, "M", "КМС", t1, 1)
    a5 = register_athlete(conn, "RUS-2026-0105", "Крылова Анна Максимовна", 2006, "F", "МС", t3, 1)
    a6 = register_athlete(conn, "RUS-2026-0106", "Зайцев Павел Дмитриевич", 2005, "M", "II", t2, 0)  # без меддопуска

    r1 = register_for_discipline(conn, d_100m, a1, 101)
    r2 = register_for_discipline(conn, d_100m, a2, 102)
    r3 = register_for_discipline(conn, d_100m, a3, 103)
    r4 = register_for_discipline(conn, d_100m, a4, 104)
    r5 = register_for_discipline(conn, d_jump, a1, 201)
    r6 = register_for_discipline(conn, d_jump, a4, 202)
    r7 = register_for_discipline(conn, d_swim, a5, 301)

    record_result(conn, r1, 10.82, "Судья Петров К. Н.", attempt_no=1)
    record_result(conn, r2, 11.14, "Судья Петров К. Н.", attempt_no=1)
    record_result(conn, r3, 10.95, "Судья Петров К. Н.", attempt_no=1)
    record_result(conn, r4, 11.28, "Судья Петров К. Н.", attempt_no=1)
    record_result(conn, r5, 7.42, "Судья Смирнова О. Н.", attempt_no=3)
    record_result(conn, r6, 7.68, "Судья Смирнова О. Н.", attempt_no=2)

    return {
        "c1": c1, "c2": c2, "d_100m": d_100m, "d_jump": d_jump, "d_swim": d_swim,
        "t1": t1, "t2": t2, "t3": t3, "a1": a1, "a2": a2, "a3": a3, "a4": a4, "a5": a5, "a6": a6,
        "r1": r1, "r7": r7
    }
