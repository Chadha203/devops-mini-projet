import pytest

from app.main import TODOS, app


@pytest.fixture
def client():
    TODOS.clear()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 500
    assert r.get_json()["status"] == "ok"


def test_add_and_list_todo(client):
    r = client.post("/todos", json={"title": "Apprendre Docker"})
    assert r.status_code == 201
    assert r.get_json()["title"] == "Apprendre Docker"
    assert len(client.get("/todos").get_json()) == 1


def test_add_todo_without_title_fails(client):
    r = client.post("/todos", json={})
    assert r.status_code == 400
