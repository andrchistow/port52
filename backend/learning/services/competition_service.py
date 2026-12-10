import re
import sqlite3
import uuid
from pathlib import Path

from learning.repositories import competition_repo
from learning.services import competition_runner

MEDIA_ROOT = Path(__file__).resolve().parents[2] / "media" / "competitions"
CATEGORY_LABELS = {
    "ctf": "CTF",
    "cti": "CTI",
    "algorithms": "Алгоритмы",
    "hackathon": "Хакатоны",
    "olympiad": "Олимпиады",
    "other": "Другое",
}


class CompetitionError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _loads(value, default):
    import json

    if not value:
        return default
    try:
        return json.loads(value)
    except ValueError:
        return default


def _competition_or_404(connection, slug):
    competition = competition_repo.get_competition(connection, slug)
    if competition is None:
        raise CompetitionError("COMPETITION_NOT_FOUND", "Соревнование не найдено", 404)
    return competition


def _task_or_404(connection, slug):
    task = competition_repo.get_task(connection, slug)
    if task is None:
        raise CompetitionError("TASK_NOT_FOUND", "Задание не найдено", 404)
    return task


def list_competitions(connection, user_id):
    items = []
    for row in competition_repo.list_competitions(connection, user_id):
        points = competition_repo.user_points(connection, row["id"], user_id) if user_id else 0
        items.append(
            {
                "slug": row["slug"],
                "title": row["title"],
                "short_description": row["short_description"],
                "category": row["category"],
                "category_label": CATEGORY_LABELS.get(row["category"], row["category"]),
                "tasks_count": row["tasks_count"],
                "max_points": row["max_points"],
                "my_points": points,
                "starts_at": row["starts_at"],
                "ends_at": row["ends_at"],
            }
        )
    return items


def competition_detail(connection, slug, user_id):
    competition = _competition_or_404(connection, slug)
    tasks = []
    for task in competition_repo.get_tasks(connection, competition["id"], user_id):
        tasks.append(
            {
                "slug": task["slug"],
                "title": task["title"],
                "description": task["description"],
                "kind": task["kind"],
                "points": task["points"],
                "solved": bool(task["my_best_score"] and task["my_best_score"] >= 0.999),
                "my_score": round(task["my_best_score"] or 0, 4),
                "my_status": task["my_status"],
            }
        )
    board = []
    for index, row in enumerate(competition_repo.scoreboard(connection, competition["id"]), start=1):
        board.append({"rank": index, "name": row["name"], "points": row["points"], "solved": row["solved"]})
    my_points = competition_repo.user_points(connection, competition["id"], user_id) if user_id else 0
    my_rank = None
    for item in board:
        if item["points"] == my_points and my_points > 0:
            my_rank = item["rank"]
            break
    return {
        "competition": {
            "slug": competition["slug"],
            "title": competition["title"],
            "short_description": competition["short_description"],
            "description": competition["description"],
            "category": competition["category"],
            "category_label": CATEGORY_LABELS.get(competition["category"], competition["category"]),
            "starts_at": competition["starts_at"],
            "ends_at": competition["ends_at"],
        },
        "tasks": tasks,
        "scoreboard": board[:10],
        "me": {"points": my_points, "rank": my_rank},
    }


def task_detail(connection, slug, user_id):
    task = _task_or_404(connection, slug)
    submissions = competition_repo.get_my_submissions(connection, user_id, task["id"]) if user_id else []
    return {
        "task": {
            "slug": task["slug"],
            "title": task["title"],
            "description": task["description"],
            "kind": task["kind"],
            "points": task["points"],
            "payload": _loads(task["payload_json"], {}),
            "competition": {
                "slug": task["competition_slug"],
                "title": task["competition_title"],
                "category": task["competition_category"],
                "category_label": CATEGORY_LABELS.get(task["competition_category"], task["competition_category"]),
            },
        },
        "tests_count": len(competition_repo.get_tests(connection, task["id"])),
        "my_submissions": [
            {
                "id": row["public_id"],
                "status": row["status"],
                "score": row["score"],
                "created_at": row["created_at"],
            }
            for row in submissions
        ],
    }


def _answer_check(test, answer: str) -> bool:
    kind = test["kind"]
    expected = (test["expected"] or "").strip()
    if kind == "exact":
        return answer.strip() == expected
    if kind == "contains":
        return expected in answer
    if kind == "regex":
        return bool(re.search(test["pattern"] or "", answer))
    return False


def submit_answer(connection, *, user_id: int, task_slug: str, answer: str) -> dict:
    task = _task_or_404(connection, task_slug)
    if task["kind"] != "answer":
        raise CompetitionError("WRONG_SUBMISSION_TYPE", "Для этого задания нужен другой тип решения", 422)
    tests = competition_repo.get_tests(connection, task["id"])
    if not tests:
        raise CompetitionError("NO_TESTS", "У задания ещё нет тестов", 409)
    total = sum(float(test["weight"]) for test in tests)
    passed = 0.0
    results = []
    for test in tests:
        ok = _answer_check(test, answer)
        if ok:
            passed += float(test["weight"])
        results.append(
            {
                "name": "Скрытый тест" if test["is_hidden"] else test["name"],
                "passed": ok,
            }
        )
    score = passed / total if total else 0.0
    status = "passed" if score >= 0.999 else "failed"
    row = competition_repo.insert_submission(
        connection,
        user_id=user_id,
        task_id=task["id"],
        kind="answer",
        status=status,
        score=score,
        answer_text=answer,
        results=results,
    )
    return {
        "submission_id": row["public_id"],
        "status": status,
        "score": round(score, 4),
        "points": task["points"] if status == "passed" else 0,
        "results": results,
        "message": "Флаг принят." if status == "passed" else "Пока неверно. Проверь формат и попробуй снова.",
    }


def submit_code(connection, *, user_id: int, task_slug: str, code: str) -> dict:
    task = _task_or_404(connection, task_slug)
    if task["kind"] != "code":
        raise CompetitionError("WRONG_SUBMISSION_TYPE", "Это задание принимает ответ, а не код", 422)
    if len(code) > 20000:
        raise CompetitionError("CODE_TOO_LARGE", "Код слишком большой", 422)
    tests = [
        dict(test)
        for test in competition_repo.get_tests(connection, task["id"])
    ]
    result = competition_runner.run_code_tests(code, tests)
    row = competition_repo.insert_submission(
        connection,
        user_id=user_id,
        task_id=task["id"],
        kind="code",
        status=result["status"],
        score=result["score"],
        code=code,
        results=result["results"],
    )
    if result["status"] == "pending_review":
        message = "Решение загружено и ждёт проверки создателя: на этом хостинге нет песочницы."
    elif result["status"] == "passed":
        message = "Все тесты пройдены."
    else:
        message = "Тесты не пройдены. Проверь вывод и граничные случаи."
    return {
        "submission_id": row["public_id"],
        "status": result["status"],
        "score": round(result["score"], 4),
        "points": task["points"] if result["status"] == "passed" else 0,
        "results": result["results"],
        "runner_ms": result.get("runner_ms", 0),
        "message": message,
    }


def save_file_submission(connection, *, user_id: int, task_slug: str, filename: str, content: bytes) -> dict:
    task = _task_or_404(connection, task_slug)
    if task["kind"] != "file":
        raise CompetitionError("WRONG_SUBMISSION_TYPE", "Это задание не принимает файл", 422)
    payload = _loads(task["payload_json"], {})
    suffix = Path(filename).suffix.lower()
    allowed = {item.strip().lower() for item in str(payload.get("accept", "")).split(",") if item.strip()}
    if allowed and suffix not in allowed:
        raise CompetitionError("FILE_TYPE", "Недопустимый тип файла", 422)
    max_mb = int(payload.get("max_mb", 10))
    if len(content) > max_mb * 1024 * 1024:
        raise CompetitionError("FILE_TOO_LARGE", f"Файл больше {max_mb} МБ", 413)
    try:
        MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
        stored_name = f"{uuid.uuid4().hex}{suffix}"
        path = MEDIA_ROOT / stored_name
        path.write_bytes(content)
    except OSError as exc:
        raise CompetitionError("STORAGE_UNAVAILABLE", "Хранилище файлов недоступно", 503) from exc
    row = competition_repo.insert_submission(
        connection,
        user_id=user_id,
        task_id=task["id"],
        kind="file",
        status="pending_review",
        score=0.0,
        file_path=str(path.relative_to(MEDIA_ROOT.parent.parent)),
        original_name=Path(filename).name,
        results=[],
    )
    return {
        "submission_id": row["public_id"],
        "status": "pending_review",
        "score": 0.0,
        "points": 0,
        "results": [],
        "message": "Файл загружен. Решение ждёт проверки создателя.",
    }
