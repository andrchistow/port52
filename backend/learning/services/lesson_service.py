import json
import re
import sqlite3

from learning.repositories import content_repo, lesson_repo
from learning.services import gamification_service


class LessonError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400, details: dict | None = None):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(message)


def _loads(value: str | None, default):
    if not value:
        return default
    try:
        return json.loads(value)
    except ValueError:
        return default


def _ensure_enrolled(connection, user_id: int, course_id: int) -> None:
    if content_repo.get_enrollment(connection, user_id, course_id) is None:
        raise LessonError("NOT_ENROLLED", "Сначала запишитесь на курс", 403)


def _lesson_or_404(connection, key: str):
    lesson = lesson_repo.get_lesson(connection, key)
    if lesson is None:
        raise LessonError("LESSON_NOT_FOUND", "Урок не найден", 404)
    return lesson


def _is_completed(connection, user_id: int, course_id: int, lesson_key: str) -> bool:
    row = lesson_repo.get_progress(connection, user_id, course_id, lesson_key)
    return bool(row and row["state"] == "completed")


def _ensure_unlocked(connection, user_id: int, lesson) -> None:
    rule = _loads(lesson["unlock_rule_json"], {})
    rule_type = rule.get("type", "sequential")
    if rule_type == "always":
        return
    if rule_type == "lesson_completed":
        required_key = rule.get("lesson_key")
        if required_key and not _is_completed(connection, user_id, lesson["course_id"], required_key):
            raise LessonError("LESSON_LOCKED", "Сначала завершите предыдущий урок", 409,
                              {"missing": [{"lesson_key": required_key}]})
        return
    if rule_type == "module_completed":
        module_key = rule.get("module_key")
        lessons = content_repo.get_lessons(connection, lesson["course_version_id"])
        for item in lessons:
            if item["module_key"] == module_key and not _is_completed(
                connection, user_id, lesson["course_id"], item["stable_key"]
            ):
                raise LessonError("LESSON_LOCKED", "Сначала завершите модуль", 409,
                                  {"missing": [{"lesson_key": item["stable_key"]}]})
        return

    lessons = content_repo.get_lessons(connection, lesson["course_version_id"])
    keys = [item["stable_key"] for item in lessons]
    try:
        index = keys.index(lesson["stable_key"])
    except ValueError:
        return
    if index == 0:
        return
    previous_key = keys[index - 1]
    if not _is_completed(connection, user_id, lesson["course_id"], previous_key):
        raise LessonError("LESSON_LOCKED", "Урок откроется после предыдущего шага", 409,
                          {"missing": [{"lesson_key": previous_key}]})


def _exercise_meta(connection, user_id: int, exercise) -> dict:
    attempts = connection.execute(
        "SELECT COUNT(*) AS n, COALESCE(MAX(best_score), 0) AS best, MAX(is_correct) AS passed "
        "FROM (SELECT is_correct, score AS best_score FROM user_exercise_attempts WHERE user_id = ? AND exercise_key = ?)",
        (user_id, exercise["stable_key"]),
    ).fetchone()
    return {
        "key": exercise["stable_key"],
        "type": exercise["type"],
        "prompt": _loads(exercise["prompt_json"], {}),
        "payload": _loads(exercise["payload_json"], {}),
        "difficulty": exercise["difficulty"],
        "xp_base": exercise["xp_base"],
        "verification": exercise["verification"],
        "is_required": bool(exercise["is_required"]),
        "hint_count": len(lesson_repo.get_hints(connection, exercise["id"])),
        "status": {
            "attempts": int(attempts["n"]),
            "passed": bool(attempts["passed"]),
            "best_score": float(attempts["best"]) if attempts["n"] else None,
        },
    }


def get_lesson(connection: sqlite3.Connection, user_id: int, key: str) -> dict:
    lesson = _lesson_or_404(connection, key)
    _ensure_enrolled(connection, user_id, lesson["course_id"])
    _ensure_unlocked(connection, user_id, lesson)

    blocks = [
        {
            "key": row["stable_key"],
            "type": row["type"],
            "payload": _loads(row["payload_json"], {}),
            "order": row["sort_order"],
        }
        for row in lesson_repo.get_blocks(connection, lesson["id"])
    ]
    exercises = [
        _exercise_meta(connection, user_id, exercise)
        for exercise in lesson_repo.get_exercises(connection, lesson["id"])
    ]
    progress = lesson_repo.get_progress(connection, user_id, lesson["course_id"], key)
    session = lesson_repo.get_active_session(connection, user_id, lesson["id"])
    next_lesson = lesson_repo.next_lesson(connection, lesson)

    return {
        "key": lesson["stable_key"],
        "title": lesson["title"],
        "objective": lesson["objective"],
        "summary": lesson["summary"],
        "kind": lesson["kind"],
        "estimated_minutes": lesson["estimated_minutes"],
        "xp_reward": lesson["xp_reward"],
        "module": {"key": lesson["module_key"], "title": lesson["module_title"]},
        "course": {"slug": lesson["course_slug"], "title": lesson["course_title"]},
        "blocks": blocks,
        "exercises": exercises,
        "progress": {
            "state": progress["state"] if progress else "not_started",
            "best_score": progress["best_score"] if progress else 0,
            "completed": bool(progress and progress["state"] == "completed"),
        },
        "session": {
            "id": session["id"],
            "expires_at": session["expires_at"],
        } if session else None,
        "next": {
            "key": next_lesson["stable_key"],
            "title": next_lesson["title"],
            "href": f"/learning/lesson.html?key={next_lesson['stable_key']}",
        } if next_lesson else None,
    }


def start_lesson(connection: sqlite3.Connection, user_id: int, key: str) -> dict:
    lesson = _lesson_or_404(connection, key)
    _ensure_enrolled(connection, user_id, lesson["course_id"])
    _ensure_unlocked(connection, user_id, lesson)
    session = lesson_repo.get_active_session(connection, user_id, lesson["id"])
    if session is None:
        session = lesson_repo.create_session(
            connection,
            user_id=user_id,
            lesson_id=lesson["id"],
            lesson_key=key,
            course_id=lesson["course_id"],
        )
    return {"session_id": session["id"], "expires_at": session["expires_at"], "lesson_key": key}


def _normalize(value) -> str:
    return str(value if value is not None else "").replace("\r\n", "\n").strip()


def _grade(exercise, answer: dict) -> tuple[bool, float, str | None, str]:
    solution = _loads(exercise["solution_json"], {})
    exercise_type = exercise["type"]
    if exercise_type == "single_choice":
        correct = answer.get("option_key") == solution.get("correct_key")
        return correct, 1.0 if correct else 0.0, None if correct else "WRONG_OPTION", "Верно." if correct else "Это не тот вариант."
    if exercise_type == "predict_output":
        actual = _normalize(answer.get("value"))
        expected = _normalize(solution.get("expected"))
        correct = actual == expected
        message = "Верно." if correct else f"Ожидалось: {expected or 'пусто'}."
        return correct, 1.0 if correct else 0.0, None if correct else "WRONG_OUTPUT", message
    if exercise_type == "fill_blanks":
        actual = _normalize(answer.get("value"))
        expected = _normalize(solution.get("value"))
        correct = actual == expected
        return correct, 1.0 if correct else 0.0, None if correct else "WRONG_BLANK", "Верно." if correct else "Пропуск заполнен неверно."
    if exercise_type == "find_error":
        try:
            actual = int(answer.get("line"))
        except (TypeError, ValueError):
            actual = -1
        correct = actual == int(solution.get("line", -1))
        message = "Верно." if correct else solution.get("explanation", "Ошибка в другой строке.")
        return correct, 1.0 if correct else 0.0, None if correct else "WRONG_LINE", message
    if exercise_type == "order_lines":
        actual = answer.get("order") or []
        expected = solution.get("order") or []
        if not isinstance(actual, list):
            actual = []
        score = 0.0
        if expected:
            score = sum(1 for a, b in zip(actual, expected) if a == b) / len(expected)
        correct = actual == expected
        message = "Верно: строки стоят в нужном порядке." if correct else "Порядок пока не тот. Начни с создания переменной."
        return correct, score, None if correct else "WRONG_ORDER", message
    if exercise_type == "code":
        actual = _normalize(answer.get("output"))
        expected = _normalize(solution.get("expected_output"))
        patterns = solution.get("patterns") or []
        if patterns:
            lines = [line for line in actual.split("\n") if line.strip()]
            correct = len(lines) >= len(patterns) and all(
                re.search(pattern, line) for pattern, line in zip(patterns, lines)
            )
        else:
            correct = bool(actual) and actual == expected
        if correct:
            return True, 1.0, None, "Верно. Вывод совпал с ожидаемым."
        if not actual:
            return False, 0.0, "NO_OUTPUT", "Программа ничего не вывела или вывод не удалось получить."
        if patterns:
            expected = "\n".join(patterns)
        return False, 0.0, "WRONG_OUTPUT", f"Ожидалось:\n{expected}\nПолучено:\n{actual}"
    return False, 0.0, "UNSUPPORTED", "Проверка этого типа пока не подключена."


def attempt(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    exercise_key: str,
    session_id: str,
    answer: dict,
    client: dict | None = None,
) -> dict:
    exercise = lesson_repo.get_exercise(connection, exercise_key)
    if exercise is None:
        raise LessonError("EXERCISE_NOT_FOUND", "Упражнение не найдено", 404)
    _ensure_enrolled(connection, user_id, exercise["course_id"])
    lesson_row = lesson_repo.get_lesson(connection, exercise["lesson_key"])
    if lesson_row is not None:
        _ensure_unlocked(connection, user_id, lesson_row)

    session = lesson_repo.get_session(connection, session_id)
    if session is None or session["user_id"] != user_id:
        raise LessonError("SESSION_MISMATCH", "Сессия урока не найдена", 409)
    if session["lesson_id"] != exercise["lesson_id"]:
        raise LessonError("SESSION_MISMATCH", "Упражнение из другого урока", 409)
    if session["status"] != "active":
        raise LessonError("SESSION_EXPIRED", "Сессия урока завершена", 410)

    lesson_repo.touch_session(connection, session_id)
    correct, score, feedback_code, message = _grade(exercise, answer)
    client = client or {}
    hints_used = int(client.get("hints_used") or 0)
    duration_ms = client.get("duration_ms")
    attempt_no = lesson_repo.next_attempt_no(connection, user_id, exercise["id"])
    row = lesson_repo.insert_attempt(
        connection,
        user_id=user_id,
        exercise=exercise,
        session_id=session_id,
        attempt_no=attempt_no,
        answer=answer,
        score=score,
        is_correct=correct,
        feedback_code=feedback_code,
        hints_used=hints_used,
        duration_ms=int(duration_ms) if isinstance(duration_ms, (int, float)) else None,
    )
    lesson_repo.upsert_progress(
        connection,
        user_id=user_id,
        course_id=exercise["course_id"],
        lesson_id=exercise["lesson_id"],
        lesson_key=exercise["lesson_key"],
        score=score,
        completed=False,
    )
    xp_awarded = 0
    if correct:
        gamification_service.update_mastery(
            connection,
            user_id=user_id,
            lesson_id=exercise["lesson_id"],
            score=score,
        )
        xp_awarded = gamification_service.award_xp(
            connection,
            user_id=user_id,
            reason="exercise_correct",
            source_type="exercise",
            source_id=exercise_key,
            xp=exercise["xp_base"],
        )
    return {
        "attempt_id": row["public_id"],
        "exercise_key": exercise_key,
        "status": "correct" if correct else "incorrect",
        "verification": exercise["verification"],
        "score": score,
        "xp_awarded": xp_awarded,
        "is_correct": correct,
        "feedback": {
            "code": feedback_code,
            "title": "Верно" if correct else "Пока не так",
            "message": message,
        },
        "next_action": "next_step" if correct else "retry",
    }


def hint(connection: sqlite3.Connection, user_id: int, exercise_key: str, level: int) -> dict:
    exercise = lesson_repo.get_exercise(connection, exercise_key)
    if exercise is None:
        raise LessonError("EXERCISE_NOT_FOUND", "Упражнение не найдено", 404)
    _ensure_enrolled(connection, user_id, exercise["course_id"])
    hints = lesson_repo.get_hints(connection, exercise["id"])
    if level < 1 or level > len(hints):
        raise LessonError("HINT_NOT_FOUND", "Подсказка не найдена", 404)
    return {
        "level": level,
        "text": hints[level - 1]["text"],
        "next_level": level + 1 if level < len(hints) else None,
    }


def complete(connection: sqlite3.Connection, user_id: int, lesson_key: str, session_id: str) -> dict:
    lesson = _lesson_or_404(connection, lesson_key)
    _ensure_enrolled(connection, user_id, lesson["course_id"])
    _ensure_unlocked(connection, user_id, lesson)
    session = lesson_repo.get_session(connection, session_id)
    if session is None or session["user_id"] != user_id or session["lesson_key"] != lesson_key:
        raise LessonError("SESSION_MISMATCH", "Сессия урока не найдена", 409)

    exercises = lesson_repo.get_exercises(connection, lesson["id"])
    required = [exercise for exercise in exercises if exercise["is_required"]]
    passed = lesson_repo.passed_exercise_keys(connection, user_id, lesson_key, session_id)
    missing = [
        {"key": exercise["stable_key"], "title": exercise["prompt_json"]}
        for exercise in required
        if exercise["stable_key"] not in passed
    ]
    if missing:
        raise LessonError(
            "LESSON_INCOMPLETE",
            "Осталось выполнить обязательные задания.",
            409,
            {"missing": [{"key": item["key"]} for item in missing]},
        )

    previous = lesson_repo.get_progress(connection, user_id, lesson["course_id"], lesson_key)
    first_completion = not (previous and previous["state"] == "completed")
    score = len(passed) / len(required) if required else 1.0
    lesson_repo.upsert_progress(
        connection,
        user_id=user_id,
        course_id=lesson["course_id"],
        lesson_id=lesson["id"],
        lesson_key=lesson_key,
        score=score,
        completed=True,
    )
    xp_awarded = 0
    if first_completion:
        reason = "checkpoint_passed" if lesson["kind"] == "checkpoint" else (
            "project_completed" if lesson["kind"] == "project" else "lesson_completed"
        )
        xp_awarded = gamification_service.award_xp(
            connection,
            user_id=user_id,
            reason=reason,
            source_type="lesson",
            source_id=lesson_key,
            xp=lesson["xp_reward"],
        )
        gamification_service.schedule_reviews(connection, user_id=user_id, lesson_id=lesson["id"])
        gamification_service.update_mastery(
            connection,
            user_id=user_id,
            lesson_id=lesson["id"],
            score=score,
        )
    connection.execute(
        "UPDATE user_lesson_sessions SET status = 'completed', completed_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?",
        (session_id,),
    )
    connection.commit()
    next_lesson = lesson_repo.next_lesson(connection, lesson)
    return {
        "lesson_key": lesson_key,
        "completed": True,
        "first_completion": first_completion,
        "score": round(score, 4),
        "xp_awarded": xp_awarded,
        "next": {
            "key": next_lesson["stable_key"],
            "title": next_lesson["title"],
            "href": f"/learning/lesson.html?key={next_lesson['stable_key']}",
        } if next_lesson else None,
    }
