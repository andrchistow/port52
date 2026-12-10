-- Соревнования КИТ: CTF, CTI, алгоритмические задачи, хакатоны.
-- Решения принимаются как ответ, код или файл; тесты видны только серверу.

CREATE TABLE IF NOT EXISTS competitions (
    id                INTEGER PRIMARY KEY,
    slug              TEXT NOT NULL UNIQUE,
    title             TEXT NOT NULL,
    short_description TEXT NOT NULL,
    description       TEXT NOT NULL,
    category          TEXT NOT NULL
                      CHECK (category IN ('ctf', 'cti', 'algorithms', 'hackathon', 'other')),
    status            TEXT NOT NULL DEFAULT 'draft'
                      CHECK (status IN ('draft', 'published', 'archived')),
    cover_url         TEXT,
    starts_at         TEXT,
    ends_at           TEXT,
    created_by        INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS competition_tasks (
    id             INTEGER PRIMARY KEY,
    competition_id INTEGER NOT NULL REFERENCES competitions(id) ON DELETE CASCADE,
    slug           TEXT NOT NULL,
    title          TEXT NOT NULL,
    description    TEXT NOT NULL,
    kind           TEXT NOT NULL DEFAULT 'answer'
                   CHECK (kind IN ('answer', 'code', 'file')),
    points         INTEGER NOT NULL DEFAULT 100 CHECK (points > 0),
    payload_json   TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(payload_json)),
    sort_order     INTEGER NOT NULL DEFAULT 0,
    created_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE (competition_id, slug)
);

CREATE TABLE IF NOT EXISTS competition_tests (
    id         INTEGER PRIMARY KEY,
    task_id    INTEGER NOT NULL REFERENCES competition_tasks(id) ON DELETE CASCADE,
    name       TEXT NOT NULL,
    kind       TEXT NOT NULL DEFAULT 'exact'
               CHECK (kind IN ('exact', 'contains', 'regex', 'stdout')),
    input      TEXT NOT NULL DEFAULT '',
    expected   TEXT,
    pattern    TEXT,
    is_hidden  INTEGER NOT NULL DEFAULT 0 CHECK (is_hidden IN (0,1)),
    weight     REAL NOT NULL DEFAULT 1.0 CHECK (weight > 0),
    timeout_ms INTEGER NOT NULL DEFAULT 3000 CHECK (timeout_ms BETWEEN 100 AND 15000),
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS competition_submissions (
    id               INTEGER PRIMARY KEY,
    public_id        TEXT NOT NULL UNIQUE,
    user_id          INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    task_id          INTEGER NOT NULL REFERENCES competition_tasks(id) ON DELETE CASCADE,
    kind             TEXT NOT NULL CHECK (kind IN ('answer', 'code', 'file')),
    answer_text      TEXT,
    code             TEXT,
    file_path        TEXT,
    original_name    TEXT,
    status           TEXT NOT NULL DEFAULT 'pending_review'
                     CHECK (status IN ('passed', 'failed', 'pending_review', 'error')),
    score            REAL NOT NULL DEFAULT 0 CHECK (score BETWEEN 0 AND 1),
    max_score        REAL NOT NULL DEFAULT 1,
    test_results_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(test_results_json)),
    created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX IF NOT EXISTS idx_competition_tasks ON competition_tasks(competition_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_competition_tests ON competition_tests(task_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_competition_submissions_user ON competition_submissions(user_id, task_id, created_at DESC);
