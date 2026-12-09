import json
import sqlite3


def _loads(value: str | None, default):
    if not value:
        return default
    try:
        return json.loads(value)
    except ValueError:
        return default


def list_tracks(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT t.*,
               (SELECT COUNT(*) FROM courses c
                WHERE c.track_id = t.id AND c.status = 'published') AS courses_count
        FROM learning_tracks t
        WHERE t.status = 'published'
        ORDER BY t.sort_order, t.id
        """
    ).fetchall()


def get_track(connection: sqlite3.Connection, slug: str) -> sqlite3.Row | None:
    return connection.execute(
        "SELECT * FROM learning_tracks WHERE slug = ? AND status = 'published'", (slug,)
    ).fetchone()


def list_courses(
    connection: sqlite3.Connection,
    *,
    track: str | None = None,
    level: str | None = None,
    query: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[sqlite3.Row], bool]:
    where = ["c.status = 'published'", "t.status = 'published'"]
    params: list[object] = []
    if track:
        where.append("t.slug = ?")
        params.append(track)
    if level:
        where.append("c.level = ?")
        params.append(level)
    if query:
        where.append("(c.title LIKE ? OR c.short_description LIKE ?)")
        like = f"%{query.strip()}%"
        params.extend([like, like])
    sql = f"""
        SELECT c.*, t.slug AS track_slug, t.title AS track_title,
               (SELECT COUNT(*) FROM course_modules m WHERE m.course_version_id = c.current_version_id) AS modules_count,
               (SELECT COALESCE(SUM(m.estimated_minutes), 0) FROM course_modules m WHERE m.course_version_id = c.current_version_id) AS module_minutes,
               (SELECT COUNT(*) FROM lessons l WHERE l.course_version_id = c.current_version_id AND l.kind = 'lesson') AS lessons_count,
               (SELECT COUNT(*) FROM lessons l WHERE l.course_version_id = c.current_version_id AND l.kind = 'checkpoint') AS checkpoints_count,
               (SELECT COUNT(*) FROM lessons l WHERE l.course_version_id = c.current_version_id AND l.kind = 'project') AS projects_count,
               (SELECT GROUP_CONCAT(DISTINCT s.key) FROM lessons l
                JOIN lesson_skills ls ON ls.lesson_id = l.id
                JOIN skills s ON s.id = ls.skill_id
                WHERE l.course_version_id = c.current_version_id) AS skill_keys
        FROM courses c
        JOIN learning_tracks t ON t.id = c.track_id
        WHERE {' AND '.join(where)}
        ORDER BY c.id
        LIMIT ? OFFSET ?
    """
    rows = connection.execute(sql, (*params, limit + 1, offset)).fetchall()
    return rows[:limit], len(rows) > limit


def get_course(connection: sqlite3.Connection, slug: str) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT c.*, t.slug AS track_slug, t.title AS track_title
        FROM courses c
        JOIN learning_tracks t ON t.id = c.track_id
        WHERE c.slug = ? AND c.status = 'published' AND t.status = 'published'
        """,
        (slug,),
    ).fetchone()


def get_structure(connection: sqlite3.Connection, version_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT m.id AS module_id, m.stable_key AS module_key, m.title AS module_title,
               m.summary AS module_summary, m.objectives_json, m.sort_order AS module_sort,
               m.estimated_minutes AS module_minutes,
               l.id AS lesson_id, l.stable_key AS lesson_key, l.title AS lesson_title,
               l.objective, l.summary AS lesson_summary, l.kind, l.estimated_minutes,
               l.xp_reward, l.sort_order AS lesson_sort, l.is_required, l.unlock_rule_json
        FROM course_modules m
        LEFT JOIN lessons l ON l.module_id = m.id
        WHERE m.course_version_id = ?
        ORDER BY m.sort_order, l.sort_order
        """,
        (version_id,),
    ).fetchall()


def get_lessons(connection: sqlite3.Connection, version_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT l.*, m.stable_key AS module_key, m.title AS module_title, m.sort_order AS module_sort
        FROM lessons l
        JOIN course_modules m ON m.id = l.module_id
        WHERE l.course_version_id = ?
        ORDER BY m.sort_order, l.sort_order
        """,
        (version_id,),
    ).fetchall()


def get_first_lesson(connection: sqlite3.Connection, version_id: int) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT l.* FROM lessons l
        JOIN course_modules m ON m.id = l.module_id
        WHERE l.course_version_id = ?
        ORDER BY m.sort_order, l.sort_order
        LIMIT 1
        """,
        (version_id,),
    ).fetchone()


def get_course_skills(connection: sqlite3.Connection, version_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT DISTINCT s.key, s.title, s.difficulty
        FROM lessons l
        JOIN lesson_skills ls ON ls.lesson_id = l.id
        JOIN skills s ON s.id = ls.skill_id
        WHERE l.course_version_id = ?
        ORDER BY s.key
        """,
        (version_id,),
    ).fetchall()


def get_enrollment(connection: sqlite3.Connection, user_id: int, course_id: int) -> sqlite3.Row | None:
    return connection.execute(
        "SELECT * FROM user_course_enrollments WHERE user_id = ? AND course_id = ?",
        (user_id, course_id),
    ).fetchone()


def list_enrollments(connection: sqlite3.Connection, user_id: int) -> dict[int, sqlite3.Row]:
    rows = connection.execute(
        "SELECT * FROM user_course_enrollments WHERE user_id = ?", (user_id,)
    ).fetchall()
    return {row["course_id"]: row for row in rows}


def get_progress(connection: sqlite3.Connection, user_id: int, course_id: int) -> dict[str, sqlite3.Row]:
    rows = connection.execute(
        "SELECT * FROM user_lesson_progress WHERE user_id = ? AND course_id = ?",
        (user_id, course_id),
    ).fetchall()
    return {row["lesson_key"]: row for row in rows}


def enroll(connection: sqlite3.Connection, *, user_id: int, course_id: int, version_id: int) -> sqlite3.Row:
    connection.execute(
        """
        INSERT INTO user_course_enrollments(user_id, course_id, course_version_id)
        VALUES(?, ?, ?)
        """,
        (user_id, course_id, version_id),
    )
    connection.execute(
        "UPDATE user_course_enrollments SET last_activity_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE user_id = ? AND course_id = ?",
        (user_id, course_id),
    )
    connection.commit()
    return get_enrollment(connection, user_id, course_id)


def course_counts(connection: sqlite3.Connection, version_id: int) -> dict[str, int]:
    row = connection.execute(
        """
        SELECT
          (SELECT COUNT(*) FROM course_modules WHERE course_version_id = ?) AS modules,
          (SELECT COUNT(*) FROM lessons WHERE course_version_id = ? AND kind = 'lesson') AS lessons,
          (SELECT COUNT(*) FROM lessons WHERE course_version_id = ? AND kind = 'checkpoint') AS checkpoints,
          (SELECT COUNT(*) FROM lessons WHERE course_version_id = ? AND kind = 'project') AS projects
        """,
        (version_id, version_id, version_id, version_id),
    ).fetchone()
    return dict(row)
