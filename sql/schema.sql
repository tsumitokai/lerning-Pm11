-- ArenaScore DB: База данных учета спортивных соревнований и участников (3НФ, SQLite 3)
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS competitions (
    competition_id INTEGER PRIMARY KEY AUTOINCREMENT,
    comp_code      TEXT NOT NULL UNIQUE,
    title          TEXT NOT NULL,
    sport_kind     TEXT NOT NULL,
    venue          TEXT NOT NULL,
    start_date     TEXT NOT NULL,
    end_date       TEXT NOT NULL,
    status         TEXT NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'active', 'finished', 'cancelled')),
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS disciplines (
    discipline_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    competition_id INTEGER NOT NULL REFERENCES competitions(competition_id) ON DELETE CASCADE,
    disc_code      TEXT NOT NULL,
    title          TEXT NOT NULL,
    measure_unit   TEXT NOT NULL CHECK (measure_unit IN ('seconds', 'points', 'meters', 'kilograms')),
    sort_order     TEXT NOT NULL CHECK (sort_order IN ('ASC', 'DESC')),
    max_entries    INTEGER NOT NULL DEFAULT 64 CHECK (max_entries > 0),
    UNIQUE(competition_id, disc_code)
);

CREATE TABLE IF NOT EXISTS teams (
    team_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    team_code      TEXT NOT NULL UNIQUE,
    title          TEXT NOT NULL,
    region         TEXT NOT NULL,
    coach_name     TEXT NOT NULL,
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS athletes (
    athlete_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    license_no     TEXT NOT NULL UNIQUE,
    full_name      TEXT NOT NULL,
    birth_year     INTEGER NOT NULL CHECK (birth_year BETWEEN 1950 AND 2016),
    gender         TEXT NOT NULL CHECK (gender IN ('M', 'F')),
    sport_rank     TEXT NOT NULL CHECK (sport_rank IN ('Б/Р', 'III', 'II', 'I', 'КМС', 'МС', 'МСМК')),
    team_id        INTEGER REFERENCES teams(team_id) ON DELETE SET NULL,
    medical_valid  INTEGER NOT NULL DEFAULT 1 CHECK (medical_valid IN (0, 1)),
    registered_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS registrations (
    reg_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    discipline_id  INTEGER NOT NULL REFERENCES disciplines(discipline_id) ON DELETE CASCADE,
    athlete_id     INTEGER NOT NULL REFERENCES athletes(athlete_id) ON DELETE RESTRICT,
    bib_number     INTEGER NOT NULL CHECK (bib_number > 0),
    reg_status     TEXT NOT NULL DEFAULT 'confirmed' CHECK (reg_status IN ('pending', 'confirmed', 'withdrawn', 'disqualified')),
    registered_at  TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(discipline_id, athlete_id),
    UNIQUE(discipline_id, bib_number)
);

CREATE TABLE IF NOT EXISTS results (
    result_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    reg_id         INTEGER NOT NULL UNIQUE REFERENCES registrations(reg_id) ON DELETE CASCADE,
    attempt_no     INTEGER NOT NULL DEFAULT 1 CHECK (attempt_no BETWEEN 1 AND 6),
    score_value    REAL NOT NULL CHECK (score_value >= 0),
    is_valid       INTEGER NOT NULL DEFAULT 1 CHECK (is_valid IN (0, 1)),
    judge_name     TEXT NOT NULL,
    protocol_hash  TEXT NOT NULL,
    recorded_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Автономный журнал аудита (без FK-связей к оперативным таблицам для сохранения истории после удалений)
CREATE TABLE IF NOT EXISTS audit_log (
    log_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_name    TEXT NOT NULL,
    entity_id      INTEGER NOT NULL,
    action_type    TEXT NOT NULL,
    actor_role     TEXT NOT NULL DEFAULT 'system',
    details        TEXT NOT NULL,
    logged_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Индексы для ускорения регламентных запросов и формирования протоколов
CREATE INDEX IF NOT EXISTS idx_competitions_dates ON competitions(start_date, status);
CREATE INDEX IF NOT EXISTS idx_disciplines_comp   ON disciplines(competition_id);
CREATE INDEX IF NOT EXISTS idx_athletes_team      ON athletes(team_id);
CREATE INDEX IF NOT EXISTS idx_athletes_rank      ON athletes(sport_rank, gender);
CREATE INDEX IF NOT EXISTS idx_regs_discipline    ON registrations(discipline_id, reg_status);
CREATE INDEX IF NOT EXISTS idx_regs_athlete       ON registrations(athlete_id);
CREATE INDEX IF NOT EXISTS idx_results_score      ON results(score_value, is_valid);
CREATE INDEX IF NOT EXISTS idx_audit_entity       ON audit_log(entity_name, logged_at);

-- Триггеры целостности и автоматического протоколирования
CREATE TRIGGER IF NOT EXISTS trg_reg_check_medical
BEFORE INSERT ON registrations
WHEN (SELECT medical_valid FROM athletes WHERE athlete_id = NEW.athlete_id) = 0
BEGIN
    SELECT RAISE(ABORT, 'Медицинский допуск участника недействителен');
END;

CREATE TRIGGER IF NOT EXISTS trg_reg_audit_insert
AFTER INSERT ON registrations
BEGIN
    INSERT INTO audit_log(entity_name, entity_id, action_type, actor_role, details)
    VALUES ('registrations', NEW.reg_id, 'REGISTER', 'secretary',
            'disc=' || NEW.discipline_id || ';athlete=' || NEW.athlete_id || ';bib=' || NEW.bib_number);
END;

CREATE TRIGGER IF NOT EXISTS trg_result_audit_insert
AFTER INSERT ON results
BEGIN
    INSERT INTO audit_log(entity_name, entity_id, action_type, actor_role, details)
    VALUES ('results', NEW.result_id, 'RECORD_RESULT', 'chief_judge',
            'reg=' || NEW.reg_id || ';score=' || NEW.score_value || ';valid=' || NEW.is_valid);
END;

-- Представления для итоговых протоколов и командного зачета
CREATE VIEW IF NOT EXISTS v_discipline_standings AS
SELECT
    c.comp_code,
    c.title AS competition_title,
    d.discipline_id,
    d.disc_code,
    d.title AS discipline_title,
    d.measure_unit,
    d.sort_order,
    r.bib_number,
    a.license_no,
    a.full_name,
    a.sport_rank,
    COALESCE(t.title, 'Личный зачет') AS team_title,
    res.score_value,
    res.attempt_no,
    res.is_valid,
    res.judge_name
FROM results res
JOIN registrations r ON r.reg_id = res.reg_id
JOIN disciplines d   ON d.discipline_id = r.discipline_id
JOIN competitions c  ON c.competition_id = d.competition_id
JOIN athletes a      ON a.athlete_id = r.athlete_id
LEFT JOIN teams t    ON t.team_id = a.team_id
WHERE r.reg_status = 'confirmed' AND res.is_valid = 1;

CREATE VIEW IF NOT EXISTS v_team_medal_summary AS
SELECT
    t.team_id,
    t.team_code,
    t.title AS team_title,
    t.region,
    COUNT(DISTINCT a.athlete_id) AS athletes_count,
    COUNT(DISTINCT r.reg_id) AS entries_count,
    COUNT(DISTINCT res.result_id) AS finished_results
FROM teams t
LEFT JOIN athletes a      ON a.team_id = t.team_id
LEFT JOIN registrations r ON r.athlete_id = a.athlete_id AND r.reg_status = 'confirmed'
LEFT JOIN results res     ON res.reg_id = r.reg_id AND res.is_valid = 1
GROUP BY t.team_id, t.team_code, t.title, t.region;

CREATE VIEW IF NOT EXISTS v_competition_readiness AS
SELECT
    c.competition_id,
    c.comp_code,
    c.title,
    c.status,
    COUNT(DISTINCT d.discipline_id) AS disciplines_cnt,
    COUNT(DISTINCT r.reg_id) AS confirmed_entries,
    COUNT(DISTINCT res.result_id) AS recorded_results
FROM competitions c
LEFT JOIN disciplines d   ON d.competition_id = c.competition_id
LEFT JOIN registrations r ON r.discipline_id = d.discipline_id AND r.reg_status = 'confirmed'
LEFT JOIN results res     ON res.reg_id = r.reg_id
GROUP BY c.competition_id, c.comp_code, c.title, c.status;
