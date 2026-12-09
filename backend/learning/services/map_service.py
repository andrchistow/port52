import json
import sqlite3

from learning.repositories import content_repo
from learning.services import progress_service


def _rule(value: str | None) -> dict:
    try:
        parsed = json.loads(value or "{}")
        return parsed if isinstance(parsed, dict) else {}
    except ValueError:
        return {}


def build_map(connection: sqlite3.Connection, course_row, user: dict | None, enrolled: bool) -> dict:
    version_id = course_row["current_version_id"]
    lessons = content_repo.get_lessons(connection, version_id)
    progress = (
        content_repo.get_progress(connection, user["user_id"], course_row["id"])
        if user and enrolled
        else {}
    )
    completed = {key for key, row in progress.items() if row["state"] == "completed"}
    module_lessons: dict[str, list[str]] = {}
    for lesson in lessons:
        module_lessons.setdefault(lesson["module_key"], []).append(lesson["stable_key"])

    nodes_by_module: dict[str, list[dict]] = {}
    current: dict | None = None
    previous_completed = True

    for index, lesson in enumerate(lessons, start=1):
        key = lesson["stable_key"]
        row = progress.get(key)
        state: str
        if key in completed:
            state = "completed"
        elif row is not None and row["state"] == "needs_review":
            state = "needs_review"
        elif user is None or not enrolled:
            state = "available" if index == 1 else "locked"
        else:
            rule = _rule(lesson["unlock_rule_json"])
            rule_type = rule.get("type", "sequential")
            if rule_type == "always":
                available = True
            elif rule_type == "lesson_completed":
                available = rule.get("lesson_key") in completed
            elif rule_type == "module_completed":
                module_key = rule.get("module_key")
                available = bool(module_key) and all(
                    item in completed for item in module_lessons.get(module_key, [])
                )
            else:
                available = previous_completed
            state = "available" if available else "locked"

        if state == "available" and current is None:
            state = "current"
        if state == "current":
            current = {
                "key": key,
                "title": lesson["title"],
                "module_key": lesson["module_key"],
            }

        node = {
            "key": key,
            "type": lesson["kind"],
            "title": lesson["title"],
            "state": state,
            "href": f"/learning/lesson.html?key={key}",
            "score": round(row["best_score"], 4) if row is not None else None,
            "is_required": bool(lesson["is_required"]),
            "index": index,
        }
        nodes_by_module.setdefault(lesson["module_key"], []).append(node)
        previous_completed = key in completed

    modules: list[dict] = []
    for lesson in lessons:
        module_key = lesson["module_key"]
        if any(module["key"] == module_key for module in modules):
            continue
        nodes = nodes_by_module.get(module_key, [])
        required = [node for node in nodes if node["is_required"]]
        done = [node for node in required if node["state"] == "completed"]
        percent = round(len(done) / len(required), 4) if required else 0.0
        modules.append(
            {
                "key": module_key,
                "title": lesson["module_title"],
                "progress": percent,
                "collapsed_by_default": False,
                "nodes": nodes,
            }
        )

    if current is None:
        for module in modules:
            for node in module["nodes"]:
                if node["state"] == "available":
                    current = {"key": node["key"], "title": node["title"], "module_key": module["key"]}
                    node["state"] = "current"
                    break
            if current:
                break

    percent = progress_service.course_progress(
        connection, user["user_id"], course_row
    )["percent"] if user and enrolled else 0.0

    return {
        "course": {
            "slug": course_row["slug"],
            "title": course_row["title"],
            "progress": percent,
            "level": course_row["level"],
        },
        "modules": modules,
        "current": current,
        "next_review_count": 0,
        "is_enrolled": enrolled,
    }
