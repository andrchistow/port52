-- Добавляем категорию olympiad в соревнования.
-- SQLite не умеет менять CHECK, поэтому пересобираем таблицу.

PRAGMA foreign_keys = OFF;

CREATE TABLE competitions_new (
    id                INTEGER PRIMARY KEY,
    slug              TEXT NOT NULL UNIQUE,
    title             TEXT NOT NULL,
    short_description TEXT NOT NULL,
    description       TEXT NOT NULL,
    category          TEXT NOT NULL
                      CHECK (category IN ('ctf', 'cti', 'algorithms', 'hackathon', 'olympiad', 'other')),
    status            TEXT NOT NULL DEFAULT 'draft'
                      CHECK (status IN ('draft', 'published', 'archived')),
    cover_url         TEXT,
    starts_at         TEXT,
    ends_at           TEXT,
    created_by        INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

INSERT INTO competitions_new(
    id, slug, title, short_description, description, category, status,
    cover_url, starts_at, ends_at, created_by, created_at
)
SELECT id, slug, title, short_description, description, category, status,
       cover_url, starts_at, ends_at, created_by, created_at
FROM competitions;

DROP TABLE competitions;
ALTER TABLE competitions_new RENAME TO competitions;

PRAGMA foreign_keys = ON;
