import json
import os
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import urlsplit
from uuid import UUID


@dataclass(frozen=True)
class AuthConfig:
    tenant_id: str
    audience: str
    clients: frozenset[str]
    scope: str
    users: frozenset[str]


@lru_cache
def auth_config() -> AuthConfig:
    tenant = os.environ["ENTRA_TENANT_ID"]
    audience = os.environ["ENTRA_AUDIENCE"]
    clients = frozenset(
        x.strip()
        for x in os.environ["ENTRA_ALLOWED_CLIENT_IDS"].split(",")
        if x.strip()
    )
    scope = os.environ.get("ENTRA_REQUIRED_SCOPE", "access_as_user").strip()
    # Tenant IDs are restricted before constructing the trusted JWKS URL.
    tenant = str(UUID(tenant))
    users = frozenset(
        str(UUID(x.strip()))
        for x in os.environ["ENTRA_ALLOWED_USER_IDS"].split(",")
        if x.strip()
    )
    if not audience or not clients or not scope or not users:
        raise ValueError("Entra audience, clients, users and scope must be configured")
    return AuthConfig(tenant, audience, clients, scope, users)


def user_labels(allowed_users: frozenset[str]) -> dict[str, str]:
    try:
        configured = json.loads(os.environ["ENTRA_USER_LABELS"])
        if not isinstance(configured, dict):
            raise ValueError("User labels must be an object")
        labels: dict[str, str] = {}
        for key, value in configured.items():
            if (
                not isinstance(key, str)
                or not isinstance(value, str)
                or not value.strip()
            ):
                raise ValueError("Invalid user label")
            owner = str(UUID(key))
            if owner in labels:
                raise ValueError("Duplicate user")
            labels[owner] = value.strip()
        if set(labels) != allowed_users or len(
            {name.casefold() for name in labels.values()}
        ) != len(labels):
            raise ValueError("User labels must uniquely cover the allowlist")
        return labels
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Invalid user label configuration") from exc


def cors_origins() -> list[str]:
    origins = [
        x.strip()
        for x in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",")
        if x.strip()
    ]
    for origin in origins:
        parsed = urlsplit(origin)
        if (
            parsed.scheme not in {"https", "http"}
            or not parsed.hostname
            or "*" in origin
            or parsed.username
            or parsed.password
            or parsed.path
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("CORS_ALLOWED_ORIGINS must contain exact http(s) origins")
    return origins
