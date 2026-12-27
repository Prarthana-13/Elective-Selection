import pytest
from fastapi.testclient import TestClient

import db


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    import api
    monkeypatch.setattr(api, "configured_password", lambda: "pw")
    db.init_db()
    return TestClient(api.app)


def test_rest_api(client):
    admin = {"X-Admin-Password": "pw"}
    course = {"course_code": "A1", "course_name": "Alpha", "faculty_name": "X", "seat_limit": 1}
    assert client.post("/electives", json=course).status_code == 401
    assert client.post("/electives", json=course, headers=admin).status_code == 201
    pick = {"elective_id": 1, "student_name": "P", "usn": "U0001", "verification_code": "1234"}
    assert client.post("/selections", json=pick).status_code == 201
    assert client.post("/selections", json=pick).status_code == 409
    assert client.post("/selections", json={**pick, "usn": "U0002"}).status_code == 409
    assert client.get("/students/U0001/choices").status_code == 400
    mine = client.get("/students/U0001/choices", headers={"X-Verification-Code": "1234"})
    assert mine.status_code == 200 and "verification_code_hash" not in mine.json()[0]
    assert client.delete("/selections/99", headers={"X-Verification-Code": "1234"}).status_code == 404
    assert client.delete("/selections/1", headers={"X-Verification-Code": "1234"}).status_code == 200
    assert client.delete("/electives/1", headers=admin).status_code == 200
