import hashlib
import json
from pathlib import Path

from db.connection import connect

CONTENT_PATH = Path(__file__).resolve().parent / "content" / "python_fundamentals.json"


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def seed_if_needed() -> None:
    payload = json.loads(CONTENT_PATH.read_text(encoding="utf-8"))
    connection = connect()
    try:
        exists = connection.execute(
            "SELECT id FROM courses WHERE slug = ?", (payload["course"]["slug"],)
        ).fetchone()
        if exists is not None:
            return

        track = payload["track"]
        connection.execute(
            """
            INSERT INTO learning_tracks(slug, title, short_description, icon, sort_order)
            VALUES(?, ?, ?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                title = excluded.title,
                short_description = excluded.short_description,
                icon = excluded.icon,
                sort_order = excluded.sort_order
            """,
            (track["slug"], track["title"], track["short_description"], track.get("icon"), track["sort_order"]),
        )
        track_id = connection.execute(
            "SELECT id FROM learning_tracks WHERE slug = ?", (track["slug"],)
        ).fetchone()["id"]

        skill_ids: dict[str, int] = {}
        for skill in payload["skills"]:
            connection.execute(
                """
                INSERT INTO skills(key, track_id, title, description, difficulty)
                VALUES(?, ?, ?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET title = excluded.title
                """,
                (
                    skill["key"],
                    track_id,
                    skill["title"],
                    skill.get("description", ""),
                    skill.get("difficulty", 1),
                ),
            )
            skill_ids[skill["key"]] = connection.execute(
                "SELECT id FROM skills WHERE key = ?", (skill["key"],)
            ).fetchone()["id"]

        course = payload["course"]
        cursor = connection.execute(
            """
            INSERT INTO courses(
                track_id, slug, title, short_description, description, level,
                prerequisites_json, outcomes_json, status, current_version_id
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, 'published', NULL)
            """,
            (
                track_id,
                course["slug"],
                course["title"],
                course["short_description"],
                course["description"],
                course["level"],
                _json(course.get("prerequisites", [])),
                _json(course.get("outcomes", [])),
            ),
        )
        course_id = cursor.lastrowid
        content_hash = "sha256:" + hashlib.sha256(
            CONTENT_PATH.read_bytes()
        ).hexdigest()
        version = connection.execute(
            """
            INSERT INTO course_versions(
                course_id, version_no, status, changelog, content_hash, published_at
            ) VALUES(?, ?, 'published', ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))
            """,
            (course_id, course.get("version_no", 1), course.get("changelog", "Первая версия"), content_hash),
        )
        version_id = version.lastrowid
        connection.execute(
            "UPDATE courses SET current_version_id = ? WHERE id = ?", (version_id, course_id)
        )

        first_lesson = True
        for module in payload["modules"]:
            module_cursor = connection.execute(
                """
                INSERT INTO course_modules(
                    course_version_id, stable_key, title, summary, objectives_json,
                    sort_order, estimated_minutes, is_optional, unlock_rule_json
                ) VALUES(?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (
                    version_id,
                    module["stable_key"],
                    module["title"],
                    module.get("summary", ""),
                    _json(module.get("objectives", [])),
                    module["sort_order"],
                    module.get("estimated_minutes", 60),
                    _json({"type": "always"} if first_lesson else {"type": "sequential"}),
                ),
            )
            module_id = module_cursor.lastrowid

            for lesson in module["lessons"]:
                unlock = {"type": "always"} if first_lesson else {"type": "sequential"}
                lesson_cursor = connection.execute(
                    """
                    INSERT INTO lessons(
                        course_version_id, module_id, stable_key, title, objective, summary,
                        kind, estimated_minutes, xp_reward, unlock_rule_json,
                        completion_rule_json, sort_order, is_required
                    ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '{}', ?, 1)
                    """,
                    (
                        version_id,
                        module_id,
                        lesson["stable_key"],
                        lesson["title"],
                        lesson["objective"],
                        lesson.get("summary", ""),
                        lesson.get("kind", "lesson"),
                        lesson.get("estimated_minutes", 10),
                        lesson.get("xp_reward", 10),
                        _json(unlock),
                        lesson["sort_order"],
                    ),
                )
                lesson_id = lesson_cursor.lastrowid
                for skill_key in lesson.get("skills", []):
                    skill_id = skill_ids.get(skill_key)
                    if skill_id is not None:
                        connection.execute(
                            "INSERT OR IGNORE INTO lesson_skills(lesson_id, skill_id, weight) VALUES(?, ?, 1.0)",
                            (lesson_id, skill_id),
                        )
                first_lesson = False

        connection.commit()
    finally:
        connection.close()


def seed_lesson_content() -> None:
    """Обновляет блоки и упражнения, не сбрасывая прогресс пользователей."""
    from learning.content.lesson_content import LESSON_CONTENT

    connection = connect()
    try:
        course = connection.execute(
            "SELECT id, current_version_id FROM courses WHERE slug = 'python-fundamentals'"
        ).fetchone()
        if course is None or course["current_version_id"] is None:
            return
        version_id = course["current_version_id"]
        lessons = {
            row["stable_key"]: row
            for row in connection.execute(
                "SELECT id, stable_key FROM lessons WHERE course_version_id = ?",
                (version_id,),
            ).fetchall()
        }

        for lesson_key, content in LESSON_CONTENT.items():
            lesson = lessons.get(lesson_key)
            if lesson is None:
                continue
            for index, block in enumerate(content.get("blocks", []), start=1):
                connection.execute(
                    """
                    INSERT INTO lesson_blocks(lesson_id, stable_key, type, payload_json, sort_order, is_required)
                    VALUES(?, ?, ?, ?, ?, 1)
                    ON CONFLICT(lesson_id, stable_key) DO UPDATE SET
                        type = excluded.type,
                        payload_json = excluded.payload_json,
                        sort_order = excluded.sort_order
                    """,
                    (
                        lesson["id"],
                        f"blk_{lesson_key}_{index}",
                        block["type"],
                        _json(block.get("payload", {})),
                        index,
                    ),
                )

            for index, exercise in enumerate(content.get("exercises", []), start=1):
                connection.execute(
                    """
                    INSERT INTO exercises(
                        lesson_id, course_version_id, stable_key, type, prompt_json,
                        payload_json, solution_json, grading_json, difficulty,
                        xp_base, verification, is_required, sort_order
                    ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                    ON CONFLICT(course_version_id, stable_key) DO UPDATE SET
                        type = excluded.type,
                        prompt_json = excluded.prompt_json,
                        payload_json = excluded.payload_json,
                        solution_json = excluded.solution_json,
                        grading_json = excluded.grading_json,
                        difficulty = excluded.difficulty,
                        xp_base = excluded.xp_base,
                        verification = excluded.verification,
                        sort_order = excluded.sort_order
                    """,
                    (
                        lesson["id"],
                        version_id,
                        exercise["stable_key"],
                        exercise["type"],
                        _json(exercise.get("prompt", {})),
                        _json(exercise.get("payload", {})),
                        _json(exercise.get("solution", {})),
                        _json(exercise.get("grading", {})),
                        exercise.get("difficulty", 1),
                        exercise.get("xp_base", 5),
                        exercise.get("verification", "server"),
                        index,
                    ),
                )
                exercise_row = connection.execute(
                    "SELECT id FROM exercises WHERE course_version_id = ? AND stable_key = ?",
                    (version_id, exercise["stable_key"]),
                ).fetchone()
                for level, hint in enumerate(exercise.get("hints", []), start=1):
                    connection.execute(
                        """
                        INSERT INTO exercise_hints(exercise_id, level, text, unlock_after_attempts)
                        VALUES(?, ?, ?, ?)
                        ON CONFLICT(exercise_id, level) DO UPDATE SET
                            text = excluded.text,
                            unlock_after_attempts = excluded.unlock_after_attempts
                        """,
                        (exercise_row["id"], level, hint, max(0, level - 1)),
                    )

        connection.commit()
    finally:
        connection.close()


def _demo_user_row(connection):
    return connection.execute(
        "SELECT * FROM users WHERE email = ?", (__import__("config").DEMO_EMAIL,)
    ).fetchone()


def ensure_demo_user() -> None:
    """Создаёт/обновляет демо-аккаунт для хакатона."""
    import config
    from auth.security import hash_password, new_public_id

    if not config.DEMO_ACCOUNT:
        return
    connection = connect()
    try:
        user = _demo_user_row(connection)
        password_hash = hash_password(config.DEMO_PASSWORD)
        if user is None:
            connection.execute(
                """
                INSERT INTO users(public_id, email, display_name, password_hash, role, timezone)
                VALUES(?, ?, ?, ?, 'student', 'Europe/Moscow')
                """,
                (new_public_id("usr"), config.DEMO_EMAIL, config.DEMO_NAME, password_hash),
            )
        else:
            connection.execute(
                "UPDATE users SET password_hash = ?, display_name = ?, status = 'active' WHERE id = ?",
                (password_hash, config.DEMO_NAME, user["id"]),
            )
        user = _demo_user_row(connection)
        course = connection.execute(
            "SELECT id, current_version_id FROM courses WHERE slug = 'python-fundamentals'"
        ).fetchone()
        if course is not None and course["current_version_id"] is not None:
            connection.execute(
                """
                INSERT INTO user_course_enrollments(user_id, course_id, course_version_id)
                VALUES(?, ?, ?)
                ON CONFLICT(user_id, course_id) DO UPDATE SET
                    status = 'active',
                    course_version_id = excluded.course_version_id
                """,
                (user["id"], course["id"], course["current_version_id"]),
            )
        connection.commit()
    finally:
        connection.close()


def reset_demo_progress() -> None:
    """Сбрасывает демо на начало модуля 2, чтобы показ повторялся."""
    import config

    if not config.DEMO_ACCOUNT:
        return
    connection = connect()
    try:
        user = _demo_user_row(connection)
        course = connection.execute(
            "SELECT id, current_version_id FROM courses WHERE slug = 'python-fundamentals'"
        ).fetchone()
        if user is None or course is None or course["current_version_id"] is None:
            return
        connection.execute("DELETE FROM user_exercise_attempts WHERE user_id = ?", (user["id"],))
        connection.execute("DELETE FROM user_lesson_sessions WHERE user_id = ?", (user["id"],))
        connection.execute("DELETE FROM user_lesson_progress WHERE user_id = ?", (user["id"],))
        connection.execute("DELETE FROM user_xp_events WHERE user_id = ?", (user["id"],))
        connection.execute("DELETE FROM user_skill_mastery WHERE user_id = ?", (user["id"],))
        connection.execute("DELETE FROM user_review_queue WHERE user_id = ?", (user["id"],))
        lessons = connection.execute(
            """
            SELECT l.id, l.stable_key
            FROM lessons l
            JOIN course_modules m ON m.id = l.module_id
            WHERE l.course_version_id = ? AND m.stable_key = 'mod_01'
            """,
            (course["current_version_id"],),
        ).fetchall()
        for lesson in lessons:
            connection.execute(
                """
                INSERT INTO user_lesson_progress(
                    user_id, course_id, lesson_key, lesson_id, state, best_score,
                    attempts_count, started_at, completed_at, last_activity_at
                ) VALUES(?, ?, ?, ?, 'completed', 1.0, 1,
                         strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                         strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                         strftime('%Y-%m-%dT%H:%M:%fZ','now'))
                """,
                (user["id"], course["id"], lesson["stable_key"], lesson["id"]),
            )
            is_checkpoint = lesson["stable_key"] == "chk_01"
            connection.execute(
                """
                INSERT OR IGNORE INTO user_xp_events(user_id, reason, source_type, source_id, xp)
                VALUES(?, ?, 'lesson', ?, ?)
                """,
                (
                    user["id"],
                    "checkpoint_passed" if is_checkpoint else "lesson_completed",
                    lesson["stable_key"],
                    40 if is_checkpoint else 10,
                ),
            )

        module_skills = connection.execute(
            """
            SELECT DISTINCT ls.skill_id
            FROM lesson_skills ls
            JOIN lessons l ON l.id = ls.lesson_id
            JOIN course_modules m ON m.id = l.module_id
            WHERE l.course_version_id = ? AND m.stable_key = 'mod_01'
            """,
            (course["current_version_id"],),
        ).fetchall()
        from auth.security import new_public_id

        for skill in module_skills:
            connection.execute(
                """
                INSERT INTO user_skill_mastery(user_id, skill_id, score, evidence_count, state, last_practiced_at)
                VALUES(?, ?, 75, 4, 'practicing', strftime('%Y-%m-%dT%H:%M:%fZ','now'))
                """,
                (user["id"], skill["skill_id"]),
            )
            connection.execute(
                """
                INSERT INTO user_review_queue(public_id, user_id, skill_id, due_at, interval_days, status)
                VALUES(?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now', '-1 day'), 1, 'pending')
                """,
                (new_public_id("rev"), user["id"], skill["skill_id"]),
            )
        connection.commit()
    finally:
        connection.close()


def ensure_demo_peers() -> None:
    """Пять демо-профилей для визуального лидерборда. Помечены как demo по email."""
    import config
    from auth.security import hash_password, new_public_id

    if not config.DEMO_ACCOUNT:
        return
    peers = [
        ("misha@demo.port52", "Миша Орлов", 180),
        ("anya@demo.port52", "Аня Крылова", 150),
        ("irina@demo.port52", "Ирина Павлова", 110),
        ("danil@demo.port52", "Данил Соколов", 70),
        ("sasha@demo.port52", "Саша Белова", 60),
    ]
    connection = connect()
    try:
        password_hash = hash_password("demo-peer")
        for index, (email, name, xp) in enumerate(peers, start=1):
            user = connection.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if user is None:
                cursor = connection.execute(
                    """
                    INSERT INTO users(public_id, email, display_name, password_hash, role, timezone)
                    VALUES(?, ?, ?, ?, 'student', 'Europe/Moscow')
                    """,
                    (new_public_id("usr"), email, name, password_hash),
                )
                user_id = cursor.lastrowid
            else:
                user_id = user["id"]
            connection.execute(
                """
                INSERT INTO user_xp_events(user_id, reason, source_type, source_id, xp)
                VALUES(?, 'lesson_completed', 'demo_cohort', ?, ?)
                ON CONFLICT(user_id, reason, source_type, source_id) DO UPDATE SET xp = excluded.xp
                """,
                (user_id, f"demo_cohort_{index}", xp),
            )
        connection.commit()
    finally:
        connection.close()


def seed_competitions() -> None:
    path = Path(__file__).resolve().parent / "content" / "competitions.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    connection = connect()
    try:
        for competition in payload.get("competitions", []):
            exists = connection.execute(
                "SELECT id FROM competitions WHERE slug = ?", (competition["slug"],)
            ).fetchone()
            if exists is not None:
                continue
            cursor = connection.execute(
                """
                INSERT INTO competitions(
                    slug, title, short_description, description, category, status
                ) VALUES(?, ?, ?, ?, ?, 'published')
                """,
                (
                    competition["slug"],
                    competition["title"],
                    competition["short_description"],
                    competition["description"],
                    competition["category"],
                ),
            )
            competition_id = cursor.lastrowid
            for index, task in enumerate(competition.get("tasks", []), start=1):
                task_cursor = connection.execute(
                    """
                    INSERT INTO competition_tasks(
                        competition_id, slug, title, description, kind, points,
                        payload_json, sort_order
                    ) VALUES(?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        competition_id,
                        task["slug"],
                        task["title"],
                        task["description"],
                        task.get("kind", "answer"),
                        task.get("points", 100),
                        _json(task.get("payload", {})),
                        index * 10,
                    ),
                )
                task_id = task_cursor.lastrowid
                for test_index, test in enumerate(task.get("tests", []), start=1):
                    connection.execute(
                        """
                        INSERT INTO competition_tests(
                            task_id, name, kind, input, expected, pattern,
                            is_hidden, weight, timeout_ms, sort_order
                        ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            task_id,
                            test.get("name", f"Тест {test_index}"),
                            test.get("kind", "exact"),
                            test.get("input", ""),
                            test.get("expected"),
                            test.get("pattern"),
                            1 if test.get("is_hidden") else 0,
                            test.get("weight", 1.0),
                            test.get("timeout_ms", 3000),
                            test_index,
                        ),
                    )
        connection.commit()
    finally:
        connection.close()
