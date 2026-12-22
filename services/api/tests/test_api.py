import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import auth, main
from app.config import AuthConfig
from app.db import get_session
from app.main import app
from app.models import Base

TENANT = "11111111-1111-4111-8111-111111111111"
OWNER = "22222222-2222-4222-8222-222222222222"
OTHER = "33333333-3333-4333-8333-333333333333"
UNLISTED = "55555555-5555-4555-8555-555555555555"
CLIENT = "44444444-4444-4444-8444-444444444444"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
CONFIG = AuthConfig(
    TENANT,
    "api-audience",
    frozenset([CLIENT]),
    "access_as_user",
    frozenset([OWNER, OTHER]),
)


class MutationClient(TestClient):
    def request(self, method, url, **kwargs):
        headers = dict(kwargs.pop("headers", {}) or {})
        if method.upper() in {"POST", "PATCH", "DELETE"}:
            headers.setdefault("X-Request-ID", str(uuid4()))
        if method.upper() == "DELETE":
            headers.setdefault("X-Confirm-Destructive", "true")
        return super().request(method, url, headers=headers, **kwargs)


def token(**overrides):
    claims = {
        "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0",
        "tid": TENANT,
        "aud": "api-audience",
        "azp": CLIENT,
        "oid": OWNER,
        "ver": "2.0",
        "scp": "access_as_user",
        "roles": ["User"],
        "exp": 4102444800,
    }
    claims.update(overrides)
    return jwt.encode(claims, KEY, algorithm="RS256", headers={"kid": "test"})


@pytest.fixture
def client(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    @event.listens_for(engine, "connect")
    def enable_fk(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)

    def session_override():
        with Session(engine) as session:
            with session.begin():
                yield session

    monkeypatch.setattr(auth, "auth_config", lambda: CONFIG)
    monkeypatch.setattr(
        auth,
        "jwks",
        lambda _: SimpleNamespace(
            get_signing_key_from_jwt=lambda _: SimpleNamespace(key=KEY.public_key())
        ),
    )
    app.dependency_overrides[get_session] = session_override
    with MutationClient(app) as c:
        c.headers["Authorization"] = f"Bearer {token()}"
        yield c
    app.dependency_overrides.clear()
    engine.dispose()


def test_auth_signature_claims_and_owner(client):
    assert client.get("/health", headers={"Authorization": ""}).status_code == 200
    assert client.get("/projects", headers={"Authorization": ""}).status_code == 401
    for claims in [
        {"iss": "https://wrong"},
        {"tid": OTHER},
        {"aud": "wrong"},
        {"azp": OTHER},
        {"exp": 1},
        {"scp": "other"},
        {"ver": "1.0"},
        {"oid": "not-a-uuid"},
        {"roles": "Admin"},
    ]:
        assert (
            client.get(
                "/projects", headers={"Authorization": f"Bearer {token(**claims)}"}
            ).status_code
            == 401
        )
    wrong_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    bad_signature = jwt.encode(
        {"iss": "x"}, wrong_key, algorithm="RS256", headers={"kid": "test"}
    )
    assert (
        client.get(
            "/projects", headers={"Authorization": f"Bearer {bad_signature}"}
        ).status_code
        == 401
    )
    assert (
        client.get(
            "/projects", headers={"Authorization": f"Bearer {token(oid=UNLISTED)}"}
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/projects", headers={"Authorization": f"Bearer {token(roles=[])}"}
        ).status_code
        == 403
    )
    assert client.get(f"/tasks?owner_id={OTHER}").status_code == 403
    admin = {"Authorization": f"Bearer {token(roles=['Admin'])}"}
    assert client.get(f"/tasks?owner_id={OTHER}", headers=admin).json() == []
    assert client.get(f"/tasks?owner_id={UNLISTED}", headers=admin).status_code == 403


def test_user_context_hides_directory_from_standard_users(client, monkeypatch):
    monkeypatch.setenv("ENTRA_USER_LABELS", "not valid JSON")
    assert client.get("/me", headers={"Authorization": ""}).status_code == 401
    assert client.get(f"/me?owner_id={OTHER}").json() == {
        "is_admin": False,
        "users": [],
    }


def test_admin_user_context_exposes_names_without_changing_caller(client, monkeypatch):
    monkeypatch.setenv(
        "ENTRA_USER_LABELS", json.dumps({OWNER: "Admin", OTHER: "Alice"})
    )
    admin = {"Authorization": f"Bearer {token(roles=['Admin'])}"}
    response = client.get(f"/me?owner_id={OTHER}", headers=admin)
    assert response.status_code == 200
    assert response.json() == {
        "is_admin": True,
        "users": [{"id": OTHER, "name": "Alice"}],
    }
    assert client.get("/me").json() == {"is_admin": False, "users": []}


@pytest.mark.parametrize(
    "labels",
    [
        None,
        "not valid JSON",
        json.dumps({OWNER: "Admin"}),
        json.dumps({OWNER: "Admin", OTHER: "Alice", UNLISTED: "Bob"}),
        json.dumps({OWNER: "Admin", OTHER: ""}),
        json.dumps({OWNER: "Admin", OTHER: "admin"}),
    ],
)
def test_invalid_admin_labels_fail_explicitly_without_id_fallback(
    client, monkeypatch, labels
):
    if labels is None:
        monkeypatch.delenv("ENTRA_USER_LABELS", raising=False)
    else:
        monkeypatch.setenv("ENTRA_USER_LABELS", labels)
    response = client.get(
        "/me", headers={"Authorization": f"Bearer {token(roles=['Admin'])}"}
    )
    assert response.status_code == 503
    assert response.json() == {
        "detail": "Admin user labels are not configured correctly"
    }


def test_ownership_project_delete_and_completed_timestamps(client):
    project = client.post("/projects", json={"name": "P"}).json()
    p = project["id"]
    tasks = [
        client.post("/tasks", json={"title": "a", "project_id": p}),
        client.post("/tasks", json={"title": "b", "project_id": p, "completed": True}),
    ]
    assert all(r.status_code == 201 for r in tasks)
    first, second = [r.json() for r in tasks]
    assert second["completed_at"] is not None
    assert (
        client.patch(f"/tasks/{second['id']}", json={"completed": False}).json()[
            "completed_at"
        ]
        is None
    )
    assert (
        client.patch(f"/tasks/{second['id']}", json={"completed": True}).json()[
            "completed_at"
        ]
        is not None
    )
    admin = {"Authorization": f"Bearer {token(roles=['Admin'])}"}
    assert (
        client.get(f"/projects/{p}?owner_id={OTHER}", headers=admin).status_code == 404
    )
    assert (
        client.get(f"/tasks/{first['id']}?owner_id={OTHER}", headers=admin).status_code
        == 404
    )
    assert (
        client.post(
            f"/tasks?owner_id={OTHER}",
            json={"title": "x", "project_id": p},
            headers=admin,
        ).status_code
        == 404
    )
    before_first = client.get(f"/tasks/{first['id']}").json()
    before_second = client.get(f"/tasks/{second['id']}").json()
    assert client.delete(f"/projects/{p}").status_code == 204
    after_first = client.get(f"/tasks/{first['id']}").json()
    after_second = client.get(f"/tasks/{second['id']}").json()
    assert after_first == {**before_first, "project_id": None}
    assert after_second == {**before_second, "project_id": None}


def test_archived_views_reminders_and_assignment(client):
    p = client.post("/projects", json={"name": "P"}).json()["id"]
    past = "2020-01-01T00:00:00Z"
    archived_task = client.post(
        "/tasks", json={"title": "hidden", "project_id": p, "reminder_at": past}
    ).json()
    inbox = client.post("/tasks", json={"title": "visible", "reminder_at": past}).json()
    client.patch(f"/projects/{p}", json={"archived": True})
    assert [t["id"] for t in client.get("/tasks").json()] == [inbox["id"]]
    assert [t["id"] for t in client.get("/tasks?view=history").json()] == [
        archived_task["id"]
    ]
    assert [t["id"] for t in client.get("/reminders/due").json()] == [inbox["id"]]
    assert (
        client.post("/tasks", json={"title": "x", "project_id": p}).status_code == 422
    )
    assert (
        client.patch(f"/tasks/{inbox['id']}", json={"project_id": p}).status_code == 422
    )
    assert (
        client.patch(
            f"/tasks/{archived_task['id']}", json={"completed": True}
        ).status_code
        == 200
    )


def test_due_validation_timezone_and_filters(client):
    assert (
        client.post(
            "/tasks", json={"title": "bad", "due_at": "2026-01-01T00:00:00"}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/tasks",
            json={
                "title": "bad",
                "due_date": "2026-01-01",
                "due_at": "2026-01-01T00:00:00Z",
            },
        ).status_code
        == 422
    )
    task = client.post(
        "/tasks",
        json={
            "title": "Important",
            "priority": "high",
            "labels": ["work"],
            "due_date": "2026-01-01",
        },
    ).json()
    assert (
        client.patch(
            f"/tasks/{task['id']}", json={"due_at": "2026-01-01T00:00:00Z"}
        ).status_code
        == 422
    )
    assert (
        client.patch(
            f"/tasks/{task['id']}",
            json={"due_date": None, "due_at": "2026-01-01T00:00:00Z"},
        ).status_code
        == 200
    )
    assert (
        len(
            client.get(
                "/tasks",
                params={
                    "q": "important",
                    "label": "work",
                    "priority": "high",
                    "timezone": "America/Los_Angeles",
                    "due_from": "2025-12-31",
                    "due_to": "2025-12-31",
                },
            ).json()
        )
        == 1
    )
    assert client.get("/tasks?timezone=Not/AZone").status_code == 422
    assert (
        client.patch(f"/tasks/{task['id']}", json={"labels": None}).status_code == 422
    )


def test_today_upcoming_and_history_with_local_date(client, monkeypatch):
    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 1, 2, 1, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(main, "datetime", FrozenDateTime)
    today = client.post(
        "/tasks", json={"title": "local today", "due_date": "2026-01-01"}
    ).json()
    overdue = client.post(
        "/tasks", json={"title": "overdue", "due_date": "2025-12-31"}
    ).json()
    upcoming = client.post(
        "/tasks", json={"title": "future", "due_date": "2026-01-02"}
    ).json()
    done = client.post(
        "/tasks", json={"title": "done", "completed": True, "due_date": "2026-01-01"}
    ).json()
    zone = {"timezone": "America/Los_Angeles"}
    assert [
        t["id"] for t in client.get("/tasks", params={"view": "today", **zone}).json()
    ] == [overdue["id"], today["id"]]
    assert [
        t["id"]
        for t in client.get("/tasks", params={"view": "upcoming", **zone}).json()
    ] == [upcoming["id"]]
    assert [
        t["id"] for t in client.get("/tasks", params={"view": "history", **zone}).json()
    ] == [done["id"]]


def test_mutation_confirmation_idempotency_and_conflict(client):
    assert (
        client.post(
            "/tasks", json={"title": "x"}, headers={"X-Request-ID": "invalid"}
        ).status_code
        == 422
    )
    request_id = str(uuid4())
    headers = {"X-Request-ID": request_id}
    first = client.post("/tasks", json={"title": "x"}, headers=headers)
    retry = client.post("/tasks", json={"title": "x"}, headers=headers)
    assert first.status_code == retry.status_code == 201
    assert first.json() == retry.json()
    assert len(client.get("/tasks").json()) == 1
    assert (
        client.post("/tasks", json={"title": "different"}, headers=headers).status_code
        == 409
    )
    task_id = first.json()["id"]
    assert (
        client.delete(
            f"/tasks/{task_id}", headers={"X-Confirm-Destructive": "false"}
        ).status_code
        == 403
    )
    deletion = {"X-Request-ID": str(uuid4()), "X-Confirm-Destructive": "true"}
    assert client.delete(f"/tasks/{task_id}", headers=deletion).status_code == 204
    assert client.delete(f"/tasks/{task_id}", headers=deletion).status_code == 204
    assert client.get(f"/tasks/{task_id}").status_code == 404


TASK_KEYS = {
    "id",
    "owner_id",
    "project_id",
    "title",
    "description",
    "due_date",
    "due_at",
    "priority",
    "labels",
    "reminder_at",
    "completed",
    "completed_at",
    "created_at",
    "updated_at",
}
OMITTED_OPTIONAL = [
    "project_id",
    "description",
    "due_date",
    "due_at",
    "reminder_at",
    "completed_at",
]


def test_created_task_is_complete_and_replays_identically(client):
    headers = {"X-Request-ID": str(uuid4())}
    first = client.post("/tasks", json={"title": "minimal"}, headers=headers)
    retry = client.post("/tasks", json={"title": "minimal"}, headers=headers)
    assert first.status_code == retry.status_code == 201
    assert retry.content == first.content
    body = first.json()
    assert set(body) == TASK_KEYS
    assert {key: body[key] for key in OMITTED_OPTIONAL} == dict.fromkeys(
        OMITTED_OPTIONAL
    )
    assert (body["priority"], body["labels"], body["completed"]) == (
        "normal",
        [],
        False,
    )
    assert [t["id"] for t in client.get("/tasks").json()] == [body["id"]]
    assert client.get(f"/tasks/{body['id']}").json() == body


def test_blank_names_rejected_on_create_and_patch(client):
    assert client.post("/projects", json={"name": "  "}).status_code == 422
    assert client.post("/tasks", json={"title": ""}).status_code == 422
    project = client.post("/projects", json={"name": "Valid"}).json()
    task = client.post("/tasks", json={"title": "Valid"}).json()
    assert (
        client.patch(f"/projects/{project['id']}", json={"name": "\t"}).status_code
        == 422
    )
    assert client.patch(f"/tasks/{task['id']}", json={"title": " "}).status_code == 422


def test_cors_preflight_allows_only_configured_origin():
    code = """
from fastapi.testclient import TestClient
from app.main import app
c = TestClient(app)
h = {"Origin": "https://web.example", "Access-Control-Request-Method": "DELETE",
     "Access-Control-Request-Headers": "authorization,content-type,x-request-id,x-confirm-destructive,idempotency-key"}
r = c.options("/tasks/00000000-0000-4000-8000-000000000001", headers=h)
assert r.status_code == 200 and r.headers["access-control-allow-origin"] == "https://web.example"
assert "access-control-allow-credentials" not in r.headers
h["Origin"] = "https://other.example"
assert c.options("/tasks/00000000-0000-4000-8000-000000000001", headers=h).status_code == 400
"""
    env = {**os.environ, "CORS_ALLOWED_ORIGINS": "https://web.example"}
    subprocess.run([sys.executable, "-c", code], env=env, check=True)
