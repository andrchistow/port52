from db.connection import connect


def test_catalog_and_course(client):
    tracks = client.get("/api/learning/tracks")
    assert tracks.status_code == 200
    assert tracks.json()["items"][0]["slug"] == "python"

    courses = client.get("/api/learning/courses")
    assert courses.status_code == 200
    item = courses.json()["items"][0]
    assert item["slug"] == "python-fundamentals"
    assert item["modules_count"] == 7
    assert item["lessons_count"] == 27
    assert item["checkpoints_count"] == 6
    assert item["projects_count"] == 1

    detail = client.get("/api/learning/courses/python-fundamentals")
    assert detail.status_code == 200
    body = detail.json()
    assert len(body["modules"]) == 7
    assert body["modules"][0]["lessons"][0]["key"] == "lsn_what_is_python"
    assert body["skills"]


def test_map_guest_and_missing_course(client):
    response = client.get("/api/learning/courses/python-fundamentals/map")
    assert response.status_code == 200
    body = response.json()
    assert body["is_enrolled"] is False
    states = [node["state"] for module in body["modules"] for node in module["nodes"]]
    assert states[0] == "current"
    assert states[1] == "locked"
    assert body["current"]["key"] == "lsn_what_is_python"

    assert client.get("/api/learning/courses/nope/map").status_code == 404


def test_enroll_is_idempotent(client, auth):
    first = client.post("/api/learning/courses/python-fundamentals/enroll", headers=auth)
    assert first.status_code == 200, first.text
    assert first.json()["progress"]["total"] == 34
    assert first.json()["first_lesson"]["key"] == "lsn_what_is_python"

    second = client.post("/api/learning/courses/python-fundamentals/enroll", headers=auth)
    assert second.status_code == 200
    assert second.json()["enrolled_at"] == first.json()["enrolled_at"]

    assert client.post("/api/learning/courses/python-fundamentals/enroll").status_code == 401


def test_progress_and_map_after_completion(client, auth):
    client.post("/api/learning/courses/python-fundamentals/enroll", headers=auth)
    progress = client.get("/api/learning/courses/python-fundamentals/progress", headers=auth)
    assert progress.status_code == 200
    assert progress.json()["completed"] == 0

    connection = connect()
    try:
        user = connection.execute(
            "SELECT id FROM users WHERE email = 'student@example.com'"
        ).fetchone()
        course = connection.execute(
            "SELECT id FROM courses WHERE slug = 'python-fundamentals'"
        ).fetchone()
        connection.execute(
            """
            INSERT INTO user_lesson_progress(user_id, course_id, lesson_key, state, best_score, completed_at)
            VALUES(?, ?, 'lsn_what_is_python', 'completed', 1.0, strftime('%Y-%m-%dT%H:%M:%fZ','now'))
            """,
            (user["id"], course["id"]),
        )
        connection.commit()
    finally:
        connection.close()

    updated = client.get("/api/learning/courses/python-fundamentals/progress", headers=auth)
    assert updated.json()["completed"] == 1
    assert updated.json()["percent"] > 0

    course_map = client.get("/api/learning/courses/python-fundamentals/map", headers=auth).json()
    states = [node["state"] for module in course_map["modules"] for node in module["nodes"]]
    assert states[0] == "completed"
    assert states[1] == "current"
    assert course_map["current"]["key"] == "lsn_first_program"
