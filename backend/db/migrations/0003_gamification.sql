-- XP, освоение навыков и очередь повторения.

CREATE TABLE IF NOT EXISTS user_xp_events (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reason      TEXT NOT NULL CHECK (reason IN (
                    'exercise_correct', 'lesson_completed', 'checkpoint_passed',
                    'project_completed', 'review_completed')),
    source_type TEXT NOT NULL,
    source_id   TEXT NOT NULL,
    xp          INTEGER NOT NULL CHECK (xp >= 0),
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE (user_id, reason, source_type, source_id)
);

CREATE INDEX IF NOT EXISTS idx_xp_user ON user_xp_events(user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS user_skill_mastery (
    user_id          INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    skill_id         INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    score            REAL NOT NULL DEFAULT 0 CHECK (score BETWEEN 0 AND 100),
    evidence_count   INTEGER NOT NULL DEFAULT 0,
    state            TEXT NOT NULL DEFAULT 'learning'
                     CHECK (state IN ('learning', 'practicing', 'mastered', 'needs_review')),
    last_practiced_at TEXT,
    updated_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    PRIMARY KEY (user_id, skill_id)
);

CREATE TABLE IF NOT EXISTS user_review_queue (
    id               INTEGER PRIMARY KEY,
    public_id        TEXT NOT NULL UNIQUE,
    user_id          INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    skill_id         INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    due_at           TEXT NOT NULL,
    interval_days    INTEGER NOT NULL DEFAULT 1 CHECK (interval_days >= 1),
    repetitions      INTEGER NOT NULL DEFAULT 0,
    status           TEXT NOT NULL DEFAULT 'pending'
                     CHECK (status IN ('pending', 'done', 'skipped')),
    last_reviewed_at TEXT,
    created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE (user_id, skill_id)
);

CREATE INDEX IF NOT EXISTS idx_review_due ON user_review_queue(user_id, status, due_at);
