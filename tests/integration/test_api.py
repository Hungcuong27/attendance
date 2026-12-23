"""Full HTTP flow on SQLite, with a fake analyzer instead of the models."""

import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from attendance.adapters import tables
from attendance.adapters.db import get_session
from attendance.api.dependencies import get_analyzer
from attendance.config import get_settings
from attendance.main import create_app
from attendance.services.ports import EnrollmentPhoto, Probe

ADMIN = {"X-Admin-Key": "test-admin-key-0123456789"}
FACES = {
    b"an": np.array([1, 0], "f4"),
    b"binh": np.array([0, 1], "f4"),
    # Same person as "an" with a new look: 0.6 to the enrolment photos, enough to learn.
    b"an-new-look": np.array([0.6, 0.8], "f4"),
    # 0.28 to the enrolment photos (rejected), but 0.94 to "an-new-look".
    b"an-changed-more": np.array([0.28, 0.96], "f4"),
}
HERE = {"latitude": 21.0285, "longitude": 105.8542, "accuracy_m": 10}
ALL_TIME = {"start": "2000-01-01T00:00:00Z", "end": "2100-01-01T00:00:00Z"}


class FakeAnalyzer:
    model_name = "fake"

    def analyze_probe(self, photo: bytes) -> Probe:
        name, _, spoof = photo.partition(b":")
        return Probe(FACES[name], 0.1 if spoof else 0.9)

    def analyze_enrollment(self, photo: bytes) -> EnrollmentPhoto:
        return EnrollmentPhoto(FACES[photo], FACES[photo])


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    tables.Base.metadata.create_all(engine)
    factory = sessionmaker(engine)

    def session():
        with factory.begin() as s:
            yield s

    app = create_app()
    app.dependency_overrides[get_session] = session
    app.dependency_overrides[get_analyzer] = FakeAnalyzer
    return TestClient(app)


def add(client, code="NV01"):
    body = client.post("/admin/employees", json={"code": code, "name": "An"}, headers=ADMIN).json()
    return body["id"], {"Authorization": f"Bearer {body['token']}"}


def enroll(client, employee_id, photos=(b"an",) * 3, consent=True):
    return client.put(
        f"/admin/employees/{employee_id}/faces",
        files=[("photos", ("p.jpg", p)) for p in photos],
        data={"consent": consent},
        headers=ADMIN,
    )


def check_in(client, auth, photo=b"an", **where):
    return client.post(
        "/me/attendance", files={"photo": ("p.jpg", photo)}, data=HERE | where, headers=auth
    )


def test_check_in_is_recorded_once_within_the_window(client):
    employee_id, auth = add(client)
    assert enroll(client, employee_id).json() == {"photos": 3}
    first, second = check_in(client, auth).json(), check_in(client, auth).json()
    assert (first["duplicate"], second["duplicate"]) == (False, True)
    assert first["id"] == second["id"]
    assert len(client.get("/me/attendance", params=ALL_TIME, headers=auth).json()) == 1
    rows = client.get("/admin/attendance", params=ALL_TIME, headers=ADMIN).json()
    assert [r["employee_code"] for r in rows] == ["NV01"]


@pytest.mark.parametrize(
    ("photo", "where", "code"),
    [
        (b"binh", {}, "face_mismatch"),
        (b"an:screen", {}, "spoof_suspected"),
        (b"an", {"latitude": 21.1}, "outside_workplace"),
        (b"an", {"accuracy_m": 500}, "inaccurate_location"),
    ],
)
def test_rejected_check_in_records_nothing(client, photo, where, code):
    employee_id, auth = add(client)
    enroll(client, employee_id)
    response = check_in(client, auth, photo, **where)
    assert (response.status_code, response.json()["code"]) == (422, code)
    assert client.get("/me/attendance", params=ALL_TIME, headers=auth).json() == []


def test_enrollment_needs_consent_and_one_person(client):
    employee_id, auth = add(client)
    assert enroll(client, employee_id, consent=False).json()["code"] == "consent_required"
    mixed = enroll(client, employee_id, photos=(b"an", b"an", b"binh"))
    assert mixed.json()["code"] == "enrollment_rejected"
    assert check_in(client, auth).json()["code"] == "not_enrolled"


def test_deleting_faces_blocks_check_in(client):
    employee_id, auth = add(client)
    enroll(client, employee_id)
    url = f"/admin/employees/{employee_id}/faces"
    assert client.delete(url, headers=ADMIN).status_code == 204
    assert check_in(client, auth).json()["code"] == "not_enrolled"


def test_employee_sees_only_own_history(client):
    employee_id, auth = add(client)
    _, other = add(client, "NV02")
    enroll(client, employee_id)
    check_in(client, auth)
    assert client.get("/me/attendance", params=ALL_TIME, headers=other).json() == []


def test_credentials_and_conflicts(client):
    add(client)
    again = client.post("/admin/employees", json={"code": "NV01", "name": "B"}, headers=ADMIN)
    assert again.status_code == 409
    bad = client.post(
        "/admin/employees", json={"code": "X", "name": "B"}, headers={"X-Admin-Key": "x"}
    )
    assert bad.status_code == 401
    assert check_in(client, {"Authorization": "Bearer nope"}).status_code == 401
    assert enroll(client, 999).status_code == 404


def test_learning_is_observed_but_never_changes_the_decision(client, monkeypatch):
    monkeypatch.setenv("DUPLICATE_MINUTES", "0")
    monkeypatch.setenv("LEARNING_MIN_LIVENESS", "0.9")
    get_settings.cache_clear()
    employee_id, auth = add(client)
    enroll(client, employee_id)

    def report():
        return client.get("/admin/learning", params=ALL_TIME, headers=ADMIN).json()

    assert check_in(client, auth, b"an").status_code == 200
    assert check_in(client, auth, b"an-new-look").status_code == 200
    # The learned vector would accept this one; observation mode must still reject it.
    assert check_in(client, auth, b"an-changed-more").json()["code"] == "face_mismatch"
    body = report()
    assert body["counts"] == {"too_similar": 1, "learn": 1, "rejected": 1}
    assert [round(o["learned_score"], 2) for o in body["newly_accepted"]] == [0.94]

    url = f"/admin/employees/{employee_id}/learned"
    assert client.delete(url, headers=ADMIN).status_code == 204
    assert check_in(client, auth, b"an-changed-more").json()["code"] == "face_mismatch"
    assert len(report()["newly_accepted"]) == 1  # no learned vector left to accept it


def test_learning_can_be_turned_off(client, monkeypatch):
    monkeypatch.setenv("LEARNING_MODE", "off")
    get_settings.cache_clear()
    employee_id, auth = add(client)
    enroll(client, employee_id)
    assert check_in(client, auth).status_code == 200
    assert client.get("/admin/learning", params=ALL_TIME, headers=ADMIN).json()["counts"] == {}
