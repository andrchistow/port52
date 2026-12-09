import sqlite3

from auth.security import new_public_id

LEVELS = [0, 50, 150, 300, 500, 750, 1050, 1400, 1800, 2250]
RANKS = ["юнга", "матрос", "боцман", "штурман", "капитан", "лоцман", "старший помощник", "капитан дальнего плавания", "флагман", "легенда флота"]


def award_xp(connection: sqlite3.Connection, *, user_id: int, reason: str, source_type: str, source_id: str, xp: int) -> int:
    if xp <= 0:
        return 0
    cursor = connection.execute(
        """
        INSERT OR IGNORE INTO user_xp_events(user_id, reason, source_type, source_id, xp)
        VALUES(?, ?, ?, ?, ?)
        """,
        (user_id, reason, source_type, source_id, xp),
    )
    connection.commit()
    return xp if cursor.rowcount else 0


def total_xp(connection: sqlite3.Connection, user_id: int) -> int:
    row = connection.execute(
        "SELECT COALESCE(SUM(xp), 0) AS xp FROM user_xp_events WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    return int(row["xp"])


def level_info(xp: int) -> dict:
    level = 1
    for index, threshold in enumerate(LEVELS, start=1):
        if xp >= threshold:
            level = index
    next_threshold = LEVELS[level] if level < len(LEVELS) else None
    rank = RANKS[min(level - 1, len(RANKS) - 1)]
    return {"level": level, "rank": rank, "next_level_at": next_threshold, "xp": xp}


def update_mastery(connection: sqlite3.Connection, *, user_id: int, lesson_id: int, score: float) -> None:
    skills = connection.execute(
        "SELECT skill_id FROM lesson_skills WHERE lesson_id = ?", (lesson_id,)
    ).fetchall()
    target = max(0.0, min(1.0, score)) * 100
    for skill in skills:
        row = connection.execute(
            "SELECT * FROM user_skill_mastery WHERE user_id = ? AND skill_id = ?",
            (user_id, skill["skill_id"]),
        ).fetchone()
        if row is None:
            new_score = 0.2 * target
            evidence = 1
        else:
            alpha = 0.2
            new_score = row["score"] + alpha * (target - row["score"])
            evidence = row["evidence_count"] + 1
        if new_score >= 80 and evidence >= 4:
            state = "mastered"
        elif new_score >= 40:
            state = "practicing"
        else:
            state = "learning"
        connection.execute(
            """
            INSERT INTO user_skill_mastery(user_id, skill_id, score, evidence_count, state, last_practiced_at, updated_at)
            VALUES(?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'), strftime('%Y-%m-%dT%H:%M:%fZ','now'))
            ON CONFLICT(user_id, skill_id) DO UPDATE SET
                score = excluded.score,
                evidence_count = excluded.evidence_count,
                state = excluded.state,
                last_practiced_at = excluded.last_practiced_at,
                updated_at = excluded.updated_at
            """,
            (user_id, skill["skill_id"], new_score, evidence, state),
        )
    connection.commit()


def schedule_reviews(connection: sqlite3.Connection, *, user_id: int, lesson_id: int) -> None:
    skills = connection.execute(
        "SELECT skill_id FROM lesson_skills WHERE lesson_id = ?", (lesson_id,)
    ).fetchall()
    for skill in skills:
        connection.execute(
            """
            INSERT INTO user_review_queue(public_id, user_id, skill_id, due_at, interval_days, status)
            VALUES(?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now', '+1 day'), 1, 'pending')
            ON CONFLICT(user_id, skill_id) DO UPDATE SET
                due_at = excluded.due_at,
                status = 'pending',
                interval_days = 1,
                updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')
            """,
            (new_public_id("rev"), user_id, skill["skill_id"]),
        )
    connection.commit()


def skills(connection: sqlite3.Connection, user_id: int) -> list[dict]:
    rows = connection.execute(
        """
        SELECT s.key, s.title, s.difficulty, COALESCE(m.score, 0) AS score,
               COALESCE(m.evidence_count, 0) AS evidence_count,
               COALESCE(m.state, 'learning') AS state,
               (SELECT l.stable_key
                FROM lesson_skills ls JOIN lessons l ON l.id = ls.lesson_id
                WHERE ls.skill_id = s.id
                ORDER BY l.id LIMIT 1) AS lesson_key
        FROM skills s
        LEFT JOIN user_skill_mastery m ON m.skill_id = s.id AND m.user_id = ?
        ORDER BY s.id
        """,
        (user_id,),
    ).fetchall()
    return [
        {
            "key": row["key"],
            "title": row["title"],
            "difficulty": row["difficulty"],
            "score": round(row["score"], 1),
            "evidence_count": row["evidence_count"],
            "state": row["state"],
            "lesson_key": row["lesson_key"],
        }
        for row in rows
    ]


def due_reviews(connection: sqlite3.Connection, user_id: int, limit: int = 20) -> list[dict]:
    rows = connection.execute(
        """
        SELECT q.public_id AS review_id, q.due_at, q.interval_days, q.status,
               s.key AS skill_key, s.title AS skill_title,
               (SELECT l.stable_key
                FROM lesson_skills ls JOIN lessons l ON l.id = ls.lesson_id
                WHERE ls.skill_id = s.id
                ORDER BY l.id LIMIT 1) AS lesson_key
        FROM user_review_queue q
        JOIN skills s ON s.id = q.skill_id
        WHERE q.user_id = ? AND q.status = 'pending' AND q.due_at <= strftime('%Y-%m-%dT%H:%M:%fZ','now')
        ORDER BY q.due_at
        LIMIT ?
        """,
        (user_id, limit),
    ).fetchall()
    return [dict(row) for row in rows]


def complete_review(connection: sqlite3.Connection, user_id: int, review_id: str) -> dict | None:
    row = connection.execute(
        "SELECT * FROM user_review_queue WHERE public_id = ? AND user_id = ?",
        (review_id, user_id),
    ).fetchone()
    if row is None:
        return None
    connection.execute(
        """
        UPDATE user_review_queue
        SET status = 'done', last_reviewed_at = strftime('%Y-%m-%dT%H:%M:%fZ','now'),
            due_at = strftime('%Y-%m-%dT%H:%M:%fZ','now', '+3 day'),
            interval_days = 3, repetitions = repetitions + 1,
            updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')
        WHERE id = ?
        """,
        (row["id"],),
    )
    connection.commit()
    return {"review_id": review_id, "next_due_at": connection.execute(
        "SELECT due_at FROM user_review_queue WHERE id = ?", (row["id"],)
    ).fetchone()["due_at"]}


def summary(connection: sqlite3.Connection, user_id: int) -> dict:
    xp = total_xp(connection, user_id)
    info = level_info(xp)
    skill_rows = skills(connection, user_id)
    due = due_reviews(connection, user_id, limit=100)
    completed = connection.execute(
        "SELECT COUNT(*) AS n FROM user_lesson_progress WHERE user_id = ? AND state = 'completed'",
        (user_id,),
    ).fetchone()["n"]
    return {
        "xp": xp,
        "level": info["level"],
        "rank": info["rank"],
        "next_level_at": info["next_level_at"],
        "skills": skill_rows,
        "due_reviews": len(due),
        "completed_lessons": int(completed),
    }


def xp_history(connection: sqlite3.Connection, user_id: int, limit: int = 30) -> list[dict]:
    rows = connection.execute(
        """
        SELECT reason, source_type, source_id, xp, created_at
        FROM user_xp_events
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (user_id, limit),
    ).fetchall()
    labels = {
        "exercise_correct": "Упражнение",
        "lesson_completed": "Урок завершён",
        "checkpoint_passed": "Чекпоинт",
        "project_completed": "Проект",
        "review_completed": "Повторение",
    }
    return [
        {
            "reason": row["reason"],
            "label": labels.get(row["reason"], row["reason"]),
            "source": row["source_id"],
            "xp": row["xp"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def leaderboard(connection: sqlite3.Connection, user_id: int, period: str = "week", limit: int = 20) -> dict:
    if period == "all":
        rows = connection.execute(
            """
            SELECT u.id, u.display_name, u.email,
                   SUM(x.xp) AS xp, COUNT(x.id) AS events
            FROM user_xp_events x
            JOIN users u ON u.id = x.user_id
            WHERE u.status = 'active'
            GROUP BY u.id
            ORDER BY xp DESC, u.id ASC
            """
        ).fetchall()
    else:
        rows = connection.execute(
            """
            SELECT u.id, u.display_name, u.email,
                   SUM(x.xp) AS xp, COUNT(x.id) AS events
            FROM user_xp_events x
            JOIN users u ON u.id = x.user_id
            WHERE u.status = 'active'
              AND x.created_at >= strftime('%Y-%m-%dT%H:%M:%SZ','now','-7 days')
            GROUP BY u.id
            ORDER BY xp DESC, u.id ASC
            """
        ).fetchall()

    def item(row, rank):
        badge = {1: "gold", 2: "silver", 3: "bronze"}.get(rank)
        return {
            "rank": rank,
            "name": row["display_name"],
            "xp": int(row["xp"]),
            "events": int(row["events"]),
            "badge": badge,
            "is_demo": bool(row["email"] and row["email"].endswith("@demo.port52")),
            "is_me": row["id"] == user_id,
        }

    top = [item(row, index) for index, row in enumerate(rows[:limit], start=1)]
    me = None
    for index, row in enumerate(rows, start=1):
        if row["id"] == user_id:
            me = item(row, index)
            break
    if me is None:
        me = {"rank": None, "name": "", "xp": 0, "events": 0, "badge": None, "is_demo": False, "is_me": True}
    return {
        "period": period,
        "total_participants": len(rows),
        "items": top,
        "me": me,
    }
