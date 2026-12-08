-- Port 52 Learning — этап 1: пользователи, каталог, запись на курс, карта.
-- Идемпотентная миграция: можно применять на существующей базе форума.

CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    tag TEXT NOT NULL,
    code TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    public_id     TEXT NOT NULL UNIQUE,
    email         TEXT NOT NULL UNIQUE,
    display_name  TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'student'
                  CHECK (role IN ('student', 'teacher', 'admin')),
    timezone      TEXT NOT NULL DEFAULT 'Europe/Moscow',
    locale        TEXT NOT NULL DEFAULT 'ru',
    status        TEXT NOT NULL DEFAULT 'active'
                  CHECK (status IN ('active', 'blocked', 'deleted')),
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    last_login_at TEXT,
    updated_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS sessions (
    id              TEXT PRIMARY KEY,
    token_hash      TEXT NOT NULL UNIQUE,
    auth_method     TEXT NOT NULL DEFAULT 'bearer'
                    CHECK (auth_method IN ('bearer', 'cookie')),
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    expires_at      TEXT NOT NULL,
    last_seen_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    user_agent_hash TEXT,
    ip_hash         TEXT,
    revoked_at      TEXT
);

CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id, expires_at);
CREATE INDEX IF NOT EXISTS idx_sessions_expires ON sessions(expires_at);

CREATE TABLE IF NOT EXISTS learning_tracks (
    id                INTEGER PRIMARY KEY,
    slug              TEXT NOT NULL UNIQUE,
    title             TEXT NOT NULL,
    short_description TEXT NOT NULL,
    icon              TEXT,
    sort_order        INTEGER NOT NULL DEFAULT 0,
    status            TEXT NOT NULL DEFAULT 'published'
                      CHECK (status IN ('draft', 'published', 'archived')),
    created_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS skills (
    id              INTEGER PRIMARY KEY,
    key             TEXT NOT NULL UNIQUE,
    track_id        INTEGER NOT NULL REFERENCES learning_tracks(id) ON DELETE RESTRICT,
    title           TEXT NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    difficulty      INTEGER NOT NULL DEFAULT 1 CHECK (difficulty BETWEEN 1 AND 5),
    parent_skill_id INTEGER REFERENCES skills(id) ON DELETE SET NULL,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS courses (
    id                 INTEGER PRIMARY KEY,
    track_id           INTEGER NOT NULL REFERENCES learning_tracks(id) ON DELETE RESTRICT,
    slug               TEXT NOT NULL UNIQUE,
    title              TEXT NOT NULL,
    short_description  TEXT NOT NULL,
    description        TEXT NOT NULL,
    cover_url          TEXT,
    level              TEXT NOT NULL DEFAULT 'beginner'
                       CHECK (level IN ('beginner', 'basic', 'intermediate', 'advanced')),
    prerequisites_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(prerequisites_json)),
    outcomes_json      TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(outcomes_json)),
    author_user_id     INTEGER REFERENCES users(id) ON DELETE SET NULL,
    status             TEXT NOT NULL DEFAULT 'draft'
                       CHECK (status IN ('draft', 'published', 'archived')),
    current_version_id INTEGER,
    created_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS course_versions (
    id           INTEGER PRIMARY KEY,
    course_id    INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    version_no   INTEGER NOT NULL,
    status       TEXT NOT NULL DEFAULT 'draft'
                 CHECK (status IN ('draft', 'published', 'archived')),
    changelog    TEXT NOT NULL DEFAULT '',
    content_hash TEXT NOT NULL,
    created_by   INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    published_at TEXT,
    UNIQUE (course_id, version_no)
);

CREATE TABLE IF NOT EXISTS course_modules (
    id                INTEGER PRIMARY KEY,
    course_version_id INTEGER NOT NULL REFERENCES course_versions(id) ON DELETE CASCADE,
    stable_key        TEXT NOT NULL,
    title             TEXT NOT NULL,
    summary           TEXT NOT NULL DEFAULT '',
    part              TEXT,
    objectives_json   TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(objectives_json)),
    sort_order        INTEGER NOT NULL DEFAULT 0,
    estimated_minutes INTEGER NOT NULL DEFAULT 60 CHECK (estimated_minutes > 0),
    is_optional       INTEGER NOT NULL DEFAULT 0 CHECK (is_optional IN (0, 1)),
    unlock_rule_json  TEXT NOT NULL DEFAULT '{"type":"always"}' CHECK (json_valid(unlock_rule_json)),
    created_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE (course_version_id, stable_key)
);

CREATE TABLE IF NOT EXISTS lessons (
    id                   INTEGER PRIMARY KEY,
    course_version_id    INTEGER NOT NULL REFERENCES course_versions(id) ON DELETE CASCADE,
    module_id            INTEGER NOT NULL REFERENCES course_modules(id) ON DELETE CASCADE,
    stable_key           TEXT NOT NULL,
    title                TEXT NOT NULL,
    objective            TEXT NOT NULL,
    summary              TEXT NOT NULL DEFAULT '',
    kind                 TEXT NOT NULL DEFAULT 'lesson'
                         CHECK (kind IN ('lesson', 'checkpoint', 'project', 'optional')),
    estimated_minutes    INTEGER NOT NULL DEFAULT 10 CHECK (estimated_minutes > 0),
    xp_reward            INTEGER NOT NULL DEFAULT 10 CHECK (xp_reward >= 0),
    unlock_rule_json     TEXT NOT NULL DEFAULT '{"type":"always"}' CHECK (json_valid(unlock_rule_json)),
    completion_rule_json TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(completion_rule_json)),
    sort_order           INTEGER NOT NULL DEFAULT 0,
    is_required          INTEGER NOT NULL DEFAULT 1 CHECK (is_required IN (0, 1)),
    created_at           TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE (course_version_id, stable_key)
);

CREATE TABLE IF NOT EXISTS lesson_skills (
    lesson_id INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
    skill_id  INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    weight    REAL NOT NULL DEFAULT 1.0 CHECK (weight > 0),
    PRIMARY KEY (lesson_id, skill_id)
);

CREATE TABLE IF NOT EXISTS user_course_enrollments (
    id                INTEGER PRIMARY KEY,
    user_id           INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_id         INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    course_version_id INTEGER NOT NULL REFERENCES course_versions(id) ON DELETE RESTRICT,
    status            TEXT NOT NULL DEFAULT 'active'
                      CHECK (status IN ('active', 'completed', 'paused', 'dropped')),
    started_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    last_activity_at  TEXT,
    completed_at      TEXT,
    UNIQUE (user_id, course_id)
);

CREATE TABLE IF NOT EXISTS user_lesson_progress (
    id               INTEGER PRIMARY KEY,
    user_id          INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_id        INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    lesson_key       TEXT NOT NULL,
    lesson_id        INTEGER REFERENCES lessons(id) ON DELETE SET NULL,
    state            TEXT NOT NULL DEFAULT 'in_progress'
                     CHECK (state IN ('not_started', 'in_progress', 'completed', 'needs_review')),
    best_score       REAL NOT NULL DEFAULT 0 CHECK (best_score BETWEEN 0 AND 1),
    attempts_count   INTEGER NOT NULL DEFAULT 0,
    started_at       TEXT,
    completed_at     TEXT,
    last_activity_at TEXT,
    UNIQUE (user_id, course_id, lesson_key)
);

CREATE TABLE IF NOT EXISTS user_lesson_sessions (
    id             TEXT PRIMARY KEY,
    user_id        INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    lesson_id      INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
    lesson_key     TEXT NOT NULL,
    course_id      INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    started_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    last_seen_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    expires_at     TEXT NOT NULL,
    status         TEXT NOT NULL DEFAULT 'active'
                   CHECK (status IN ('active', 'completed', 'expired', 'abandoned')),
    last_block_key TEXT,
    draft_json     TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(draft_json)),
    completed_at   TEXT
);

CREATE TABLE IF NOT EXISTS idempotency_keys (
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    key           TEXT NOT NULL,
    endpoint      TEXT NOT NULL,
    request_hash  TEXT NOT NULL,
    status_code   INTEGER NOT NULL,
    response_json TEXT NOT NULL CHECK (json_valid(response_json)),
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    PRIMARY KEY (user_id, key)
);

CREATE INDEX IF NOT EXISTS idx_courses_track_status ON courses(track_id, status);
CREATE INDEX IF NOT EXISTS idx_modules_version_order ON course_modules(course_version_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_lessons_module_order ON lessons(module_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_progress_user_course ON user_lesson_progress(user_id, course_id);
CREATE INDEX IF NOT EXISTS idx_enrollments_user ON user_course_enrollments(user_id, status);
