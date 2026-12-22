import os
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import urlsplit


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
    from uuid import UUID

    tenant = str(UUID(tenant))
    users = frozenset(
        str(UUID(x.strip()))
        for x in os.environ["ENTRA_ALLOWED_USER_IDS"].split(",")
        if x.strip()
    )
    if not audience or not clients or not scope or not users:
        raise ValueError("Entra audience, clients, users and scope must be configured")
    return AuthConfig(tenant, audience, clients, scope, users)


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
