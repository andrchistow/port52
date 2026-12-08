import json
import sqlite3

from learning.repositories import content_repo


def _loads(value: str | None, default):
    if not value:
        return default
    try:
        return json.loads(value)
    except ValueError:
        return default


def track_out(row) -> dict:
    return {
        "slug": row["slug"],
        "title": row["title"],
        "short_description": row["short_description"],
        "icon": row["icon"],
        "courses_count": row["courses_count"],
    }


def course_card(connection, row, enrollment=None, progress=None) -> dict:
    skill_keys = row["skill_keys"].split(",") if row["skill_keys"] else []
    enrollment_out = None
    if enrollment is not None:
        enrollment_out = {
            "status": enrollment["status"],
            "progress": progress or 0.0,
        }
    return {
        "slug": row["slug"],
        "title": row["title"],
        "short_description": row["short_description"],
        "track": {"slug": row["track_slug"], "title": row["track_title"]},
        "level": row["level"],
        "estimated_minutes": sum(
            lesson["estimated_minutes"]
            for lesson in content_repo.get_lessons(connection, row["current_version_id"])
        ),
        "modules_count": row["modules_count"],
        "lessons_count": row["lessons_count"],
        "checkpoints_count": row["checkpoints_count"],
        "projects_count": row["projects_count"],
        "skills": skill_keys,
        "enrollment": enrollment_out,
        "cover_url": row["cover_url"],
    }


def course_detail(connection, course_row, enrollment=None, progress=None) -> dict:
    version_id = course_row["current_version_id"]
    rows = content_repo.get_structure(connection, version_id)
    modules: list[dict] = []
    by_module: dict[int, dict] = {}
    for row in rows:
        module_id = row["module_id"]
        if module_id not in by_module:
            module = {
                "key": row["module_key"],
                "title": row["module_title"],
                "summary": row["module_summary"],
                "objectives": _loads(row["objectives_json"], []),
                "estimated_minutes": row["module_minutes"],
                "sort_order": row["module_sort"],
                "lessons": [],
            }
            by_module[module_id] = module
            modules.append(module)
        if row["lesson_id"] is not None:
            by_module[module_id]["lessons"].append(
                {
                    "key": row["lesson_key"],
                    "title": row["lesson_title"],
                    "objective": row["objective"],
                    "summary": row["lesson_summary"],
                    "kind": row["kind"],
                    "estimated_minutes": row["estimated_minutes"],
                    "xp_reward": row["xp_reward"],
                    "sort_order": row["lesson_sort"],
                    "is_required": bool(row["is_required"]),
                }
            )

    enrollment_out = None
    if enrollment is not None:
        enrollment_out = {"status": enrollment["status"], "progress": progress or 0.0}

    return {
        "slug": course_row["slug"],
        "title": course_row["title"],
        "short_description": course_row["short_description"],
        "description": course_row["description"],
        "level": course_row["level"],
        "estimated_minutes": sum(module["estimated_minutes"] for module in modules),
        "prerequisites": _loads(course_row["prerequisites_json"], []),
        "outcomes": _loads(course_row["outcomes_json"], []),
        "skills": [dict(skill) for skill in content_repo.get_course_skills(connection, version_id)],
        "modules": modules,
        "enrollment": enrollment_out,
    }


def first_lesson(connection, version_id: int) -> dict | None:
    lesson = content_repo.get_first_lesson(connection, version_id)
    if lesson is None:
        return None
    return {
        "key": lesson["stable_key"],
        "title": lesson["title"],
        "href": f"/learning/lesson.html?key={lesson['stable_key']}",
    }
