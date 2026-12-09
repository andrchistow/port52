from db.connection import connect


def test_course_content_is_seeded():
    connection = connect()
    try:
        lessons = connection.execute("SELECT COUNT(*) AS n FROM lessons").fetchone()["n"]
        blocks = connection.execute("SELECT COUNT(*) AS n FROM lesson_blocks").fetchone()["n"]
        exercises = connection.execute("SELECT COUNT(*) AS n FROM exercises").fetchone()["n"]
        missing_blocks = connection.execute(
            "SELECT COUNT(*) AS n FROM lessons l LEFT JOIN lesson_blocks b ON b.lesson_id = l.id WHERE b.id IS NULL"
        ).fetchone()["n"]
        missing_exercises = connection.execute(
            "SELECT COUNT(*) AS n FROM lessons l LEFT JOIN exercises e ON e.lesson_id = l.id WHERE e.id IS NULL"
        ).fetchone()["n"]
    finally:
        connection.close()
    assert lessons == 34
    assert blocks >= 100
    assert exercises >= 60
    assert missing_blocks == 0
    assert missing_exercises == 0


def _register(client, email: str):
    response = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "correct horse battery",
            "display_name": "Ученик",
            "timezone": "Europe/Moscow",
        },
    )
    assert response.status_code == 201, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_lesson_content_and_flow(client):
    headers = _register(client, "flow@example.com")
    assert client.post(
        "/api/learning/courses/python-fundamentals/enroll", headers=headers
    ).status_code == 200

    # Следующий урок закрыт, пока не пройден предыдущий.
    assert client.get("/api/learning/lessons/lsn_first_program", headers=headers).status_code == 409

    start = client.post("/api/learning/lessons/lsn_what_is_python/start", headers=headers)
    assert start.status_code == 200
    session_id = start.json()["session_id"]

    lesson = client.get("/api/learning/lessons/lsn_what_is_python", headers=headers)
    assert lesson.status_code == 200
    body = lesson.json()
    assert body["title"] == "Что такое Python"
    assert body["blocks"][0]["type"] == "text"
    assert body["exercises"][0]["type"] == "single_choice"
    assert body["exercises"][0]["status"]["passed"] is False

    wrong = client.post(
        "/api/learning/exercises/ex_what_is_python_1/attempt",
        headers=headers,
        json={"session_id": session_id, "answer": {"option_key": "b"}},
    )
    assert wrong.status_code == 200
    assert wrong.json()["is_correct"] is False
    assert wrong.json()["feedback"]["code"] == "WRONG_OPTION"

    right = client.post(
        "/api/learning/exercises/ex_what_is_python_1/attempt",
        headers=headers,
        json={"session_id": session_id, "answer": {"option_key": "a"}},
    )
    assert right.status_code == 200
    assert right.json()["is_correct"] is True

    complete = client.post(
        "/api/learning/lessons/lsn_what_is_python/complete",
        headers=headers,
        json={"session_id": session_id},
    )
    assert complete.status_code == 200
    assert complete.json()["completed"] is True
    assert complete.json()["next"]["key"] == "lsn_first_program"

    assert client.get("/api/learning/lessons/lsn_first_program", headers=headers).status_code == 200
    assert client.get("/api/learning/lessons/lsn_variables", headers=headers).status_code == 409


def test_complete_requires_all_exercises(client):
    headers = _register(client, "flow2@example.com")
    client.post("/api/learning/courses/python-fundamentals/enroll", headers=headers)
    session = client.post(
        "/api/learning/lessons/lsn_what_is_python/start", headers=headers
    ).json()["session_id"]

    incomplete = client.post(
        "/api/learning/lessons/lsn_what_is_python/complete",
        headers=headers,
        json={"session_id": session},
    )
    assert incomplete.status_code == 409
    assert incomplete.json()["detail"]["code"] == "LESSON_INCOMPLETE"
    assert incomplete.json()["detail"]["details"]["missing"]


def test_lesson_hint(client):
    headers = _register(client, "flow3@example.com")
    client.post("/api/learning/courses/python-fundamentals/enroll", headers=headers)
    client.post("/api/learning/lessons/lsn_what_is_python/start", headers=headers)

    hint = client.post(
        "/api/learning/exercises/ex_what_is_python_1/hint",
        headers=headers,
        json={"level": 1},
    )
    assert hint.status_code == 200
    assert hint.json()["text"]
    assert hint.json()["next_level"] == 2
