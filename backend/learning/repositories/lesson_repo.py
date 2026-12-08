import json
import sqlite3
from datetime import timedelta

from auth.security import iso, new_public_id, utcnow


def get_lesson(connection: sqlite3.Connection, key: str) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT l.*, m.stable_key AS module_key, m.title AS module_title,
               m.sort_order AS module_sort, c.slug AS course_slug, c.title AS course_title,
               c.id AS course_id
        FROM lessons l
        JOIN course_modules m ON m.id = l.module_id
        JOIN course_versions v ON v.id = l.course_version_id
        JOIN courses c ON c.id = v.course_id
        WHERE l.stable_key = ? AND v.status = 'published' AND c.status = 'published'
        """,
        (key,),
    ).fetchone()


def get_blocks(connection: sqlite3.Connection, lesson_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM lesson_blocks WHERE lesson_id = ? ORDER BY sort_order, id",
        (lesson_id,),
    ).fetchall()


def get_exercises(connection: sqlite3.Connection, lesson_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM exercises WHERE lesson_id = ? ORDER BY sort_order, id",
        (lesson_id,),
    ).fetchall()


def get_exercise(connection: sqlite3.Connection, key: str) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT e.*, l.stable_key AS lesson_key, l.title AS lesson_title,
               l.course_version_id, c.id AS course_id
        FROM exercises e
        JOIN lessons l ON l.id = e.lesson_id
        JOIN courses c ON c.id = (SELECT course_id FROM course_versions WHERE id = e.course_version_id)
        WHERE e.stable_key = ?
        """,
        (key,),
    ).fetchone()


def get_hints(connection: sqlite3.Connection, exercise_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM exercise_hints WHERE exercise_id = ? ORDER BY level",
        (exercise_id,),
    ).fetchall()


def get_progress(connection: sqlite3.Connection, user_id: int, course_id: int, lesson_key: str):
    return connection.execute(
        "SELECT * FROM user_lesson_progress WHERE user_id = ? AND course_id = ? AND lesson_key = ?",
        (user_id, course_id, lesson_key),
    ).fetchone()


def get_active_session(connection: sqlite3.Connection, user_id: int, lesson_id: int):
    return connection.execute(
        """
        SELECT * FROM user_lesson_sessions
        WHERE user_id = ? AND lesson_id = ? AND status = 'active'
        ORDER BY started_at DESC LIMIT 1
        """,
        (user_id, lesson_id),
    ).fetchone()


def create_session(connection: sqlite3.Connection, *, user_id: int, lesson_id: int, lesson_key: str, course_id: int):
    session_id = new_public_id("ls")
    expires_at = iso(utcnow() + timedelta(hours=24))
    connection.execute(
        """
        INSERT INTO user_lesson_sessions(id, user_id, lesson_id, lesson_key, course_id, expires_at)
        VALUES(?, ?, ?, ?, ?, ?)
        """,
        (session_id, user_id, lesson_id, lesson_key, course_id, expires_at),
    )
    connection.commit()
    return connection.execute("SELECT * FROM user_lesson_sessions WHERE id = ?", (session_id,)).fetchone()


def get_session(connection: sqlite3.Connection, session_id: str):
    return connection.execute(
        "SELECT * FROM user_lesson_sessions WHERE id = ?", (session_id,)
    ).fetchone()


def touch_session(connection: sqlite3.Connection, session_id: str) -> None:
    connection.execute(
        "UPDATE user_lesson_sessions SET last_seen_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?",
        (session_id,),
    )
    connection.commit()


def next_attempt_no(connection: sqlite3.Connection, user_id: int, exercise_id: int) -> int:
    row = connection.execute(
        "SELECT COALESCE(MAX(attempt_no), 0) + 1 AS n FROM user_exercise_attempts WHERE user_id = ? AND exercise_id = ?",
        (user_id, exercise_id),
    ).fetchone()
    return int(row["n"])


def insert_attempt(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    exercise,
    session_id: str | None,
    attempt_no: int,
    answer: dict,
    score: float,
    is_correct: bool,
    feedback_code: str | None,
    hints_used: int,
    duration_ms: int | None,
) -> sqlite3.Row:
    public_id = new_public_id("att")
    connection.execute(
        """
        INSERT INTO user_exercise_attempts(
            public_id, user_id, exercise_id, exercise_key, lesson_key, course_id,
            session_id, attempt_no, answer_json, score, is_correct, feedback_code,
            hints_used, duration_ms, verification
        ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            public_id,
            user_id,
            exercise["id"],
            exercise["stable_key"],
            exercise["lesson_key"],
            exercise["course_id"],
            session_id,
            attempt_no,
            json.dumps(answer, ensure_ascii=False),
            score,
            1 if is_correct else 0,
            feedback_code,
            hints_used,
            duration_ms,
            exercise["verification"],
        ),
    )
    connection.commit()
    return connection.execute(
        "SELECT * FROM user_exercise_attempts WHERE public_id = ?", (public_id,)
    ).fetchone()


def passed_exercise_keys(connection: sqlite3.Connection, user_id: int, lesson_key: str, session_id: str | None):
    if session_id:
        rows = connection.execute(
            "SELECT DISTINCT exercise_key FROM user_exercise_attempts WHERE user_id = ? AND lesson_key = ? AND session_id = ? AND is_correct = 1",
            (user_id, lesson_key, session_id),
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT DISTINCT exercise_key FROM user_exercise_attempts WHERE user_id = ? AND lesson_key = ? AND is_correct = 1",
            (user_id, lesson_key),
        ).fetchall()
    return {row["exercise_key"] for row in rows}


def upsert_progress(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    course_id: int,
    lesson_id: int,
    lesson_key: str,
    score: float,
    completed: bool,
) -> None:
    connection.execute(
        """
        INSERT INTO user_lesson_progress(
            user_id, course_id, lesson_key, lesson_id, state, best_score,
            attempts_count, started_at, completed_at, last_activity_at
        ) VALUES(?, ?, ?, ?, ?, ?, 1, strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                 CASE WHEN ? THEN strftime('%Y-%m-%dT%H:%M:%fZ','now') ELSE NULL END,
                 strftime('%Y-%m-%dT%H:%M:%fZ','now'))
        ON CONFLICT(user_id, course_id, lesson_key) DO UPDATE SET
            lesson_id = excluded.lesson_id,
            state = CASE WHEN ? THEN 'completed' ELSE user_lesson_progress.state END,
            best_score = MAX(user_lesson_progress.best_score, excluded.best_score),
            attempts_count = user_lesson_progress.attempts_count + 1,
            completed_at = CASE WHEN ? THEN strftime('%Y-%m-%dT%H:%M:%fZ','now')
                                ELSE user_lesson_progress.completed_at END,
            last_activity_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')
        """,
        (
            user_id,
            course_id,
            lesson_key,
            lesson_id,
            "completed" if completed else "in_progress",
            score,
            1 if completed else 0,
            1 if completed else 0,
            1 if completed else 0,
        ),
    )
    connection.commit()


def next_lesson(connection: sqlite3.Connection, lesson) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT l.*, m.stable_key AS module_key
        FROM lessons l
        JOIN course_modules m ON m.id = l.module_id
        WHERE l.course_version_id = ?
          AND (m.sort_order > (SELECT sort_order FROM course_modules WHERE id = ?)
               OR (m.sort_order = (SELECT sort_order FROM course_modules WHERE id = ?)
                   AND l.sort_order > ?))
        ORDER BY m.sort_order, l.sort_order
        LIMIT 1
        """,
        (lesson["course_version_id"], lesson["module_id"], lesson["module_id"], lesson["sort_order"]),
    ).fetchone()
