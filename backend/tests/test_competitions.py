def _user(client, email="hunter@example.com"):
    response = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "correct horse battery",
            "display_name": "Охотник",
            "timezone": "Europe/Moscow",
        },
    )
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_competition_catalog_and_hidden_tests(client):
    response = client.get("/api/learning/competitions")
    assert response.status_code == 200
    items = response.json()["items"]
    assert {item["category"] for item in items} >= {"ctf", "cti", "algorithms", "hackathon", "olympiad", "other"}
    olympiad = next(item for item in items if item["category"] == "olympiad")
    assert olympiad["tasks_count"] == 3

    detail = client.get("/api/learning/competitions/ctf-volga")
    assert detail.status_code == 200
    assert len(detail.json()["tasks"]) == 3

    task = client.get("/api/learning/competitions/tasks/ctf-header-flag")
    assert task.status_code == 200
    assert "tests" not in task.json()
    assert "expected" not in task.text


def test_answer_submission_and_scoreboard(client):
    headers = _user(client, "flaghunter@example.com")
    response = client.post(
        "/api/learning/competitions/tasks/ctf-header-flag/submit",
        headers=headers,
        json={"kind": "answer", "answer": "PORT52{HEADER_FLAG}"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "passed"
    assert response.json()["points"] == 100

    wrong = client.post(
        "/api/learning/competitions/tasks/ctf-header-flag/submit",
        headers=headers,
        json={"kind": "answer", "answer": "nope"},
    )
    assert wrong.status_code == 200
    assert wrong.json()["status"] == "failed"

    board = client.get("/api/learning/competitions/ctf-volga/scoreboard")
    assert board.status_code == 200
    assert any(row["name"] == "Охотник" for row in board.json()["items"])


def test_code_submission_runs_or_goes_to_review(client):
    headers = _user(client, "coder@example.com")
    response = client.post(
        "/api/learning/competitions/tasks/olympiad-a-sum/submit",
        headers=headers,
        json={"kind": "code", "code": "a, b = map(int, input().split())\nprint(a + b)"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] in {"passed", "pending_review"}
    if response.json()["status"] == "passed":
        assert response.json()["points"] == 100


def test_file_submission(client):
    headers = _user(client, "uploader@example.com")
    response = client.post(
        "/api/learning/competitions/tasks/hackathon-submit/submit-file",
        headers=headers,
        files={"file": ("solution.md", b"prototype", "text/markdown")},
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "pending_review"


def test_competition_requires_auth(client):
    assert client.post(
        "/api/learning/competitions/tasks/ctf-header-flag/submit",
        json={"kind": "answer", "answer": "PORT52{HEADER_FLAG}"},
    ).status_code == 401
