import time
from types import SimpleNamespace
from uuid import uuid4

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
)
from starlette.testclient import TestClient

from app import create_app
from config import Config, load_config
from identity import AuthError, AuthUnavailable, Identity

TENANT = "11111111-1111-4111-8111-111111111111"
MCP = "22222222-2222-4222-8222-222222222222"
CLIENT = "33333333-3333-4333-8333-333333333333"
OTHER = "44444444-4444-4444-8444-444444444444"
URL = "https://mcp.example.test/mcp"


@pytest.fixture
def config():
    return Config(
        TENANT,
        MCP,
        (CLIENT,),
        "access_as_user",
        "secret-test-key",
        "a" * 40,
        "https://api.example.test",
        "api://api/access_as_user",
        URL,
        3000,
    )


def test_config_rejects_same_api_audience_and_hides_key(monkeypatch):
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = private.private_bytes(
        Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()
    ).decode()
    monkeypatch.setattr("pathlib.Path.read_text", lambda *_args, **_kwargs: pem)
    for name, value in {
        "ENTRA_TENANT_ID": TENANT,
        "ENTRA_CLIENT_ID": MCP,
        "ENTRA_ALLOWED_CLIENT_IDS": CLIENT,
        "ENTRA_CLIENT_CERTIFICATE_PATH": "unused.pem",
        "ENTRA_CLIENT_CERTIFICATE_THUMBPRINT": "a" * 40,
        "API_BASE_URL": "https://api.example.test",
        "API_SCOPE": f"api://{OTHER}/access_as_user",
        "MCP_PUBLIC_URL": URL,
    }.items():
        monkeypatch.setenv(name, value)
    assert pem not in repr(load_config())
    monkeypatch.setenv("API_SCOPE", f"api://{MCP}/access_as_user")
    with pytest.raises(ValueError):
        load_config()


def test_signed_token_validation(config):
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    identity = Identity(config)
    identity.keys.get_signing_key_from_jwt = lambda token: SimpleNamespace(
        key=private.public_key()
    )
    base = dict(
        iss=identity.issuer,
        aud=MCP,
        tid=TENANT,
        oid=OTHER,
        azp=CLIENT,
        scp="access_as_user",
        ver="2.0",
        exp=int(time.time()) + 600,
    )

    def validate(**changes):
        return identity._validate(
            jwt.encode({**base, **changes}, private, algorithm="RS256")
        )

    validate()
    for changed in (
        {"iss": "https://invalid"},
        {"aud": OTHER},
        {"tid": OTHER},
        {"azp": OTHER},
        {"exp": 1},
        {"ver": "1.0"},
        {"scp": ""},
        {"oid": ""},
    ):
        with pytest.raises(AuthError):
            validate(**changed)
    with pytest.raises(AuthError):
        identity._validate(
            jwt.encode(
                base,
                rsa.generate_private_key(public_exponent=65537, key_size=2048),
                algorithm="RS256",
            )
        )
    with pytest.raises(AuthError) as error:
        validate(scp="other")
    assert error.value.code == "insufficient_scope"
    no_scope = dict(base)
    del no_scope["scp"]
    with pytest.raises(AuthError):
        identity._validate(jwt.encode(no_scope, private, algorithm="RS256"))


def test_obo_uses_delegated_assertion_and_certificate(config, monkeypatch):
    capture = {}

    class Client:
        def __init__(self, client_id, **kwargs):
            capture.update(client_id=client_id, **kwargs)

        def acquire_token_on_behalf_of(self, **kwargs):
            capture.update(kwargs)
            return {"access_token": "api-token"}

    monkeypatch.setattr("identity.msal.ConfidentialClientApplication", Client)
    assert Identity(config)._exchange("mcp-token") == "api-token"
    assert capture["user_assertion"] == "mcp-token"
    assert capture["scopes"] == [config.api_scope]
    assert capture["client_credential"] == {
        "private_key": config.private_key,
        "thumbprint": config.thumbprint,
    }


def test_jwks_network_failure_is_not_invalid_token(config):
    identity = Identity(config)

    def offline(_token):
        raise jwt.PyJWKClientConnectionError("offline")

    identity.keys.get_signing_key_from_jwt = offline
    with pytest.raises(AuthUnavailable):
        identity._validate("unavailable")


class FakeIdentity:
    async def validate(self, token):
        if token == "bad":
            raise AuthError()
        if token == "scope":
            raise AuthError("insufficient_scope")
        if token == "offline":
            raise AuthUnavailable()

    async def exchange(self, assertion):
        assert assertion == "mcp-token"
        return "api-token"


def rpc(client, method, params=None, request_id=1):
    return client.post(
        "/mcp",
        headers={
            "Authorization": "Bearer mcp-token",
            "Accept": "application/json, text/event-stream",
        },
        json={
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
            "params": params or {},
        },
    )


def test_metadata_auth_and_tools(config):
    seen = []

    def downstream(request):
        seen.append(request)
        assert request.headers["authorization"] == "Bearer api-token"
        if request.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(
            200,
            json={
                "id": OTHER,
                "owner_id": OTHER,
                "project_id": None,
                "title": "Task",
                "description": None,
                "due_date": None,
                "due_at": None,
                "priority": "normal",
                "labels": [],
                "reminder_at": None,
                "completed": False,
                "completed_at": None,
                "created_at": "2026-01-01T00:00:00Z",
                "updated_at": "2026-01-01T00:00:00Z",
            },
        )

    app = create_app(config, FakeIdentity(), httpx.MockTransport(downstream))
    with TestClient(app, base_url="https://mcp.example.test") as client:
        metadata = client.get("/.well-known/oauth-protected-resource/mcp").json()
        assert metadata["resource"] == URL
        assert metadata["authorization_servers"] == [
            f"https://login.microsoftonline.com/{TENANT}/v2.0"
        ]
        response = client.post("/mcp")
        assert response.status_code == 401
        assert (
            'resource_metadata="https://mcp.example.test/.well-known/oauth-protected-resource/mcp"'
            in response.headers["www-authenticate"]
        )
        assert (
            client.post("/mcp", headers={"Authorization": "Bearer bad"}).status_code
            == 401
        )
        assert (
            client.post("/mcp", headers={"Authorization": "Bearer scope"}).status_code
            == 403
        )
        assert (
            client.post("/mcp", headers={"Authorization": "Bearer offline"}).status_code
            == 503
        )
        assert (
            client.post(
                "/mcp",
                headers={
                    "Authorization": "Bearer mcp-token",
                    "Host": "evil.example",
                    "Accept": "application/json, text/event-stream",
                },
                json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
            ).status_code
            == 421
        )
        assert (
            client.post(
                "/mcp",
                headers={
                    "Authorization": "Bearer mcp-token",
                    "Origin": "https://evil.example",
                },
            ).status_code
            == 403
        )
        listed = rpc(client, "tools/list").json()["result"]["tools"]
        assert {item["name"] for item in listed} == {
            "list_projects",
            "create_project",
            "get_project",
            "update_project",
            "delete_project",
            "list_tasks",
            "create_task",
            "get_task",
            "update_task",
            "delete_task",
            "list_due_reminders",
            "rename_project",
            "archive_project",
            "unarchive_project",
            "complete_task",
            "reopen_task",
            "move_task",
            "set_reminder",
            "clear_reminder",
        }
        rid, task_id = str(uuid4()), str(uuid4())
        result = rpc(
            client,
            "tools/call",
            {
                "name": "update_task",
                "arguments": {
                    "id": task_id,
                    "request_id": rid,
                    "changes": {"description": None, "completed": False},
                },
            },
        ).json()
        assert not result["result"].get("isError", False)
        assert seen[-1].url.path == f"/tasks/{task_id}"
        assert seen[-1].headers["x-request-id"] == rid
        assert seen[-1].read() == b'{"description":null,"completed":false}'
        failed = rpc(
            client,
            "tools/call",
            {
                "name": "delete_task",
                "arguments": {
                    "id": task_id,
                    "request_id": rid,
                    "confirm": False,
                },
            },
        ).json()
        assert failed["result"]["isError"]
        assert len(seen) == 1
        rpc(
            client,
            "tools/call",
            {
                "name": "delete_task",
                "arguments": {
                    "id": task_id,
                    "request_id": rid,
                    "confirm": True,
                },
            },
        )
        assert seen[-1].headers["x-confirm-destructive"] == "true"
        assert seen[-1].headers["x-request-id"] == rid
        rpc(
            client,
            "tools/call",
            {
                "name": "list_tasks",
                "arguments": {
                    "owner_id": OTHER,
                    "view": "history",
                    "project_id": "inbox",
                    "completed": False,
                    "due_from": "2026-01-02",
                },
            },
        )
        assert dict(seen[-1].url.params) == {
            "owner_id": OTHER,
            "view": "history",
            "project_id": "inbox",
            "completed": "false",
            "due_from": "2026-01-02",
        }
        before = len(seen)
        invalid = rpc(
            client,
            "tools/call",
            {
                "name": "create_task",
                "arguments": {
                    "request_id": rid,
                    "task": {"title": "x", "priority": "critical"},
                },
            },
        ).json()
        assert invalid["result"]["isError"]
        assert len(seen) == before
        rpc(
            client,
            "tools/call",
            {
                "name": "clear_reminder",
                "arguments": {
                    "id": task_id,
                    "request_id": rid,
                },
            },
        )
        assert seen[-1].read() == b'{"reminder_at":null}'
        assert seen[-1].headers["x-request-id"] == rid
        for name, extra, expected in (
            ("complete_task", {}, b'{"completed":true}'),
            ("reopen_task", {}, b'{"completed":false}'),
            ("move_task", {"project_id": None}, b'{"project_id":null}'),
            (
                "set_reminder",
                {"reminder_at": "2026-01-02T03:04:05Z"},
                b'{"reminder_at":"2026-01-02T03:04:05Z"}',
            ),
            ("rename_project", {"name": "new"}, b'{"name":"new"}'),
            ("archive_project", {}, b'{"archived":true}'),
            ("unarchive_project", {}, b'{"archived":false}'),
        ):
            rpc(
                client,
                "tools/call",
                {
                    "name": name,
                    "arguments": {"id": task_id, "request_id": rid, **extra},
                },
            )
            assert seen[-1].read() == expected
            assert seen[-1].headers["x-request-id"] == rid


def test_exchange_errors_do_not_leak(config):
    class BrokenIdentity(FakeIdentity):
        async def exchange(self, assertion):
            raise RuntimeError("sensitive-secret-value")

    app = create_app(
        config, BrokenIdentity(), httpx.MockTransport(lambda req: httpx.Response(500))
    )
    with TestClient(app, base_url="https://mcp.example.test") as client:
        response = rpc(client, "tools/call", {"name": "list_projects"}).text
        assert "sensitive-secret-value" not in response
        assert "mcp-token" not in response
        assert "api-token" not in response
