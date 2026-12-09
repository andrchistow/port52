def test_register_login_me_logout(client):
    email = "anna@example.com"
    response = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "correct horse battery",
            "display_name": "Аня",
            "timezone": "Europe/Moscow",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["token_type"] == "Bearer"
    assert body["user"]["email"] == email
    assert body["user"]["id"].startswith("usr_")
    assert "password" not in response.text

    headers = {"Authorization": f"Bearer {body['access_token']}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["user"]["display_name"] == "Аня"
    assert me.json()["user"]["id"].startswith("usr_")

    duplicate = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "correct horse battery",
            "display_name": "Аня",
        },
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"]["code"] == "EMAIL_TAKEN"

    wrong = client.post("/api/auth/login", json={"email": email, "password": "wrong"})
    assert wrong.status_code == 401

    login = client.post(
        "/api/auth/login", json={"email": email, "password": "correct horse battery"}
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    assert client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"}).status_code == 204
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_refresh_rotates_token(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "refresh@example.com",
            "password": "correct horse battery",
            "display_name": "Refresh",
        },
    )
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    refreshed = client.post("/api/auth/refresh", headers=headers)
    assert refreshed.status_code == 200
    new_token = refreshed.json()["access_token"]
    assert new_token != token

    assert client.get("/api/auth/me", headers=headers).status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_token}"}).status_code == 200


def test_demo_login_opens_variables_lesson(client):
    response = client.post("/api/auth/demo")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["user"]["email"] == "demo@port52.local"
    headers = {"Authorization": f"Bearer {body['access_token']}"}

    course_map = client.get(
        "/api/learning/courses/python-fundamentals/map", headers=headers
    )
    assert course_map.status_code == 200
    data = course_map.json()
    assert data["current"]["key"] == "lsn_variables"
    assert data["course"]["progress"] > 0
    states = {
        node["key"]: node["state"]
        for module in data["modules"]
        for node in module["nodes"]
    }
    assert states["lsn_what_is_python"] == "completed"
    assert states["chk_01"] == "completed"
    assert states["lsn_variables"] == "current"
    assert client.get("/api/learning/lessons/lsn_variables", headers=headers).status_code == 200

    board = client.get("/api/learning/leaderboard?period=week", headers=headers)
    assert board.status_code == 200
    board_data = board.json()
    assert board_data["total_participants"] >= 6
    assert board_data["items"][0]["badge"] == "gold"
    assert board_data["items"][1]["badge"] == "silver"
    assert board_data["items"][2]["badge"] == "bronze"
    assert board_data["me"]["xp"] == 80
    assert board_data["me"]["rank"] == 4

    gami = client.get("/api/learning/users/me/gamification", headers=headers)
    assert gami.status_code == 200
    assert gami.json()["xp"] == 80
    assert gami.json()["due_reviews"] > 0
    assert gami.json()["completed_lessons"] == 5

    history = client.get("/api/learning/users/me/xp-history", headers=headers)
    assert history.status_code == 200
    assert history.json()["items"]

    session = client.post(
        "/api/learning/lessons/lsn_variables/start", headers=headers
    ).json()["session_id"]
    wrong_order = client.post(
        "/api/learning/exercises/ex_variables_order_1/attempt",
        headers=headers,
        json={"session_id": session, "answer": {"order": ["l2", "l1", "l3"]}},
    )
    assert wrong_order.status_code == 200
    assert wrong_order.json()["is_correct"] is False
    right_order = client.post(
        "/api/learning/exercises/ex_variables_order_1/attempt",
        headers=headers,
        json={"session_id": session, "answer": {"order": ["l1", "l2", "l3"]}},
    )
    assert right_order.status_code == 200
    assert right_order.json()["is_correct"] is True

    due = client.get("/api/learning/reviews/due", headers=headers)
    assert due.status_code == 200
    assert due.json()["items"]
    review_id = due.json()["items"][0]["review_id"]
    completed = client.post(f"/api/learning/reviews/{review_id}/complete", headers=headers)
    assert completed.status_code == 200
    assert completed.json()["next_due_at"]


def test_cors_allows_github_pages_only(client):
    allowed = client.options(
        "/api/auth/login",
        headers={
            "Origin": "https://andrchistow.github.io",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "https://andrchistow.github.io"

    denied = client.options(
        "/api/auth/login",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert denied.headers.get("access-control-allow-origin") is None


def test_forum_api_still_works(client):
    created = client.post(
        "/posts",
        json={
            "title": "Проверка форума",
            "body": "Форум не должен сломаться.",
            "tag": "Python",
        },
    )
    assert created.status_code == 201
    assert created.json()["title"] == "Проверка форума"
    assert any(post["title"] == "Проверка форума" for post in client.get("/posts").json())
