import json
import sqlite3

from auth.security import new_public_id


def _loads(value, default):
    if not value:
        return default
    try:
        return json.loads(value)
    except ValueError:
        return default


def list_competitions(connection: sqlite3.Connection, user_id: int | None = None) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT c.*,
               (SELECT COUNT(*) FROM competition_tasks t WHERE t.competition_id = c.id) AS tasks_count,
               (SELECT COALESCE(SUM(t.points), 0) FROM competition_tasks t WHERE t.competition_id = c.id) AS max_points,
               (SELECT COALESCE(MAX(s.score), 0) FROM competition_submissions s
                JOIN competition_tasks t ON t.id = s.task_id
                WHERE s.user_id = ? AND t.competition_id = c.id) AS my_score
        FROM competitions c
        WHERE c.status = 'published'
        ORDER BY c.id
        """,
        (user_id or 0,),
    ).fetchall()


def get_competition(connection: sqlite3.Connection, slug: str) -> sqlite3.Row | None:
    return connection.execute(
        "SELECT * FROM competitions WHERE slug = ? AND status = 'published'", (slug,)
    ).fetchone()


def get_tasks(connection: sqlite3.Connection, competition_id: int, user_id: int | None = None) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT t.*,
               (SELECT MAX(s.score) FROM competition_submissions s
                WHERE s.user_id = ? AND s.task_id = t.id) AS my_best_score,
               (SELECT s.status FROM competition_submissions s
                WHERE s.user_id = ? AND s.task_id = t.id
                ORDER BY s.id DESC LIMIT 1) AS my_status
        FROM competition_tasks t
        WHERE t.competition_id = ?
        ORDER BY t.sort_order, t.id
        """,
        (user_id or 0, user_id or 0, competition_id),
    ).fetchall()


def get_task(connection: sqlite3.Connection, slug: str) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT t.*, c.slug AS competition_slug, c.title AS competition_title,
               c.category AS competition_category
        FROM competition_tasks t
        JOIN competitions c ON c.id = t.competition_id
        WHERE t.slug = ? AND c.status = 'published'
        """,
        (slug,),
    ).fetchone()


def get_tests(connection: sqlite3.Connection, task_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM competition_tests WHERE task_id = ? ORDER BY sort_order, id",
        (task_id,),
    ).fetchall()


def insert_submission(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    task_id: int,
    kind: str,
    status: str,
    score: float,
    answer_text: str | None = None,
    code: str | None = None,
    file_path: str | None = None,
    original_name: str | None = None,
    results: list[dict] | None = None,
) -> sqlite3.Row:
    public_id = new_public_id("sub")
    connection.execute(
        """
        INSERT INTO competition_submissions(
            public_id, user_id, task_id, kind, answer_text, code, file_path,
            original_name, status, score, max_score, test_results_json
        ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
        """,
        (
            public_id,
            user_id,
            task_id,
            kind,
            answer_text,
            code,
            file_path,
            original_name,
            status,
            score,
            json.dumps(results or [], ensure_ascii=False),
        ),
    )
    connection.commit()
    return connection.execute(
        "SELECT * FROM competition_submissions WHERE public_id = ?", (public_id,)
    ).fetchone()


def get_my_submissions(connection: sqlite3.Connection, user_id: int, task_id: int) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM competition_submissions WHERE user_id = ? AND task_id = ? ORDER BY id DESC LIMIT 10",
        (user_id, task_id),
    ).fetchall()


def scoreboard(connection: sqlite3.Connection, competition_id: int, limit: int = 20) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT u.display_name AS name,
               SUM(t.points * best.score) AS points,
               COUNT(*) AS solved
        FROM (
            SELECT user_id, task_id, MAX(score) AS score
            FROM competition_submissions
            GROUP BY user_id, task_id
        ) best
        JOIN competition_tasks t ON t.id = best.task_id
        JOIN users u ON u.id = best.user_id
        WHERE t.competition_id = ? AND best.score >= 0.999
        GROUP BY u.id
        ORDER BY points DESC, u.id ASC
        LIMIT ?
        """,
        (competition_id, limit),
    ).fetchall()


def user_points(connection: sqlite3.Connection, competition_id: int, user_id: int) -> int:
    row = connection.execute(
        """
        SELECT COALESCE(SUM(t.points * best.score), 0) AS points
        FROM (
            SELECT task_id, MAX(score) AS score
            FROM competition_submissions
            WHERE user_id = ?
            GROUP BY task_id
        ) best
        JOIN competition_tasks t ON t.id = best.task_id
        WHERE t.competition_id = ? AND best.score >= 0.999
        """,
        (user_id, competition_id),
    ).fetchone()
    return int(row["points"])
