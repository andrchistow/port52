-- Содержимое уроков: блоки, упражнения, подсказки, попытки.
-- Дополняет 0001, не меняет существующие таблицы.

CREATE TABLE IF NOT EXISTS lesson_blocks (
    id          INTEGER PRIMARY KEY,
    lesson_id   INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
    stable_key  TEXT NOT NULL,
    type        TEXT NOT NULL
                CHECK (type IN ('text', 'heading', 'code_example', 'callout',
                                'image', 'exercise', 'code_editor', 'summary')),
    payload_json TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(payload_json)),
    sort_order  INTEGER NOT NULL DEFAULT 0,
    is_required INTEGER NOT NULL DEFAULT 1 CHECK (is_required IN (0, 1)),
    UNIQUE (lesson_id, stable_key)
);

CREATE TABLE IF NOT EXISTS exercises (
    id              INTEGER PRIMARY KEY,
    lesson_id       INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
    course_version_id INTEGER NOT NULL REFERENCES course_versions(id) ON DELETE CASCADE,
    stable_key      TEXT NOT NULL,
    type            TEXT NOT NULL
                    CHECK (type IN ('single_choice', 'predict_output', 'fill_blanks',
                                    'find_error', 'code', 'order_lines', 'match_pairs')),
    prompt_json     TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(prompt_json)),
    payload_json    TEXT NOT NULL CHECK (json_valid(payload_json)),
    solution_json   TEXT NOT NULL CHECK (json_valid(solution_json)),
    grading_json    TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(grading_json)),
    difficulty      INTEGER NOT NULL DEFAULT 1 CHECK (difficulty BETWEEN 1 AND 5),
    xp_base         INTEGER NOT NULL DEFAULT 5 CHECK (xp_base >= 0),
    verification    TEXT NOT NULL DEFAULT 'server'
                    CHECK (verification IN ('server', 'client', 'manual')),
    is_required     INTEGER NOT NULL DEFAULT 1 CHECK (is_required IN (0, 1)),
    sort_order      INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE (course_version_id, stable_key)
);

CREATE TABLE IF NOT EXISTS exercise_hints (
    id                    INTEGER PRIMARY KEY,
    exercise_id           INTEGER NOT NULL REFERENCES exercises(id) ON DELETE CASCADE,
    level                 INTEGER NOT NULL CHECK (level BETWEEN 1 AND 4),
    text                  TEXT NOT NULL,
    unlock_after_attempts INTEGER NOT NULL DEFAULT 0 CHECK (unlock_after_attempts >= 0),
    UNIQUE (exercise_id, level)
);

CREATE TABLE IF NOT EXISTS user_exercise_attempts (
    id            INTEGER PRIMARY KEY,
    public_id     TEXT NOT NULL UNIQUE,
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    exercise_id   INTEGER NOT NULL REFERENCES exercises(id) ON DELETE RESTRICT,
    exercise_key  TEXT NOT NULL,
    lesson_key    TEXT NOT NULL,
    course_id     INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    session_id    TEXT REFERENCES user_lesson_sessions(id) ON DELETE SET NULL,
    attempt_no    INTEGER NOT NULL,
    answer_json   TEXT NOT NULL CHECK (json_valid(answer_json)),
    score         REAL NOT NULL DEFAULT 0 CHECK (score BETWEEN 0 AND 1),
    is_correct    INTEGER NOT NULL DEFAULT 0 CHECK (is_correct IN (0, 1)),
    feedback_code TEXT,
    hints_used    INTEGER NOT NULL DEFAULT 0,
    duration_ms   INTEGER,
    verification  TEXT NOT NULL DEFAULT 'server'
                  CHECK (verification IN ('server', 'client', 'manual')),
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX IF NOT EXISTS idx_lesson_blocks_order ON lesson_blocks(lesson_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_exercises_lesson_order ON exercises(lesson_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_attempts_user_exercise ON user_exercise_attempts(user_id, exercise_key);
CREATE INDEX IF NOT EXISTS idx_attempts_session ON user_exercise_attempts(session_id);
