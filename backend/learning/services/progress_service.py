import sqlite3

from learning.repositories import content_repo

WEIGHTS = {"lesson": 1, "checkpoint": 2, "project": 3, "optional": 0}


def _weight(lesson) -> int:
    return WEIGHTS.get(lesson["kind"], 1)


def course_progress(connection: sqlite3.Connection, user_id: int, course_row) -> dict:
    version_id = course_row["current_version_id"]
    lessons = content_repo.get_lessons(connection, version_id)
    progress = content_repo.get_progress(connection, user_id, course_row["id"])

    total_weight = 0
    completed_weight = 0
    completed = 0
    modules: dict[str, dict] = {}
    for lesson in lessons:
        if not lesson["is_required"]:
            continue
        module_key = lesson["module_key"]
        module = modules.setdefault(
            module_key,
            {"key": module_key, "title": lesson["module_title"], "completed": 0, "total": 0, "percent": 0.0},
        )
        weight = _weight(lesson)
        total_weight += weight
        module["total"] += 1
        row = progress.get(lesson["stable_key"])
        if row is not None and row["state"] == "completed":
            completed_weight += weight
            completed += 1
            module["completed"] += 1

    for module in modules.values():
        module["percent"] = round(module["completed"] / module["total"], 4) if module["total"] else 0.0

    return {
        "course_slug": course_row["slug"],
        "completed": completed,
        "total": sum(1 for lesson in lessons if lesson["is_required"]),
        "percent": round(completed_weight / total_weight, 4) if total_weight else 0.0,
        "modules": list(modules.values()),
    }


def completion_flags(connection: sqlite3.Connection, user_id: int, course_id: int) -> dict[str, bool]:
    progress = content_repo.get_progress(connection, user_id, course_id)
    return {key: row["state"] == "completed" for key, row in progress.items()}
