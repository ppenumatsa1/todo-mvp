from dataclasses import dataclass
from functools import lru_cache
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from .config import AuthConfig, auth_config, user_labels
from .schemas import UserOption

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Principal:
    owner_id: str
    admin: bool


@lru_cache
def jwks(tenant: str) -> PyJWKClient:
    return PyJWKClient(
        f"https://login.microsoftonline.com/{tenant}/discovery/v2.0/keys", timeout=5
    )


def validate_token(token: str, config: AuthConfig) -> Principal:
    try:
        signing_key = jwks(config.tenant_id).get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=config.audience,
            issuer=f"https://login.microsoftonline.com/{config.tenant_id}/v2.0",
            options={
                "require": ["exp", "iss", "aud", "tid", "oid", "azp", "scp", "ver"]
            },
        )
        scopes = claims.get("scp")
        roles = claims.get("roles", [])
        if (
            claims["tid"] != config.tenant_id
            or claims["ver"] != "2.0"
            or claims["azp"] not in config.clients
            or not isinstance(scopes, str)
            or config.scope not in scopes.split()
            or not isinstance(roles, list)
            or not all(isinstance(role, str) for role in roles)
        ):
            raise ValueError("Invalid token claims")
        owner_id = str(UUID(claims["oid"]))
        if owner_id not in config.users or not ({"User", "Admin"} & set(roles)):
            raise HTTPException(status_code=403, detail="User is not authorized")
        return Principal(owner_id, "Admin" in roles)
    except (jwt.PyJWTError, ValueError, TypeError, KeyError) as exc:
        raise HTTPException(
            status_code=401,
            detail="Invalid bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> Principal:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Bearer token required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return validate_token(credentials.credentials, auth_config())


def owner_options(principal: Principal) -> list[UserOption]:
    if not principal.admin:
        return []
    try:
        labels = user_labels(auth_config().users)
    except ValueError as exc:
        raise HTTPException(
            status_code=503, detail="Admin user labels are not configured correctly"
        ) from exc
    return [
        UserOption(id=UUID(owner), name=name)
        for owner, name in sorted(labels.items(), key=lambda item: item[1].casefold())
        if owner != principal.owner_id
    ]


def selected_owner(
    owner_id: UUID | None = Query(default=None),
    principal: Principal = Depends(current_principal),
) -> str:
    owner = str(owner_id) if owner_id else principal.owner_id
    if owner != principal.owner_id and not principal.admin:
        raise HTTPException(status_code=403, detail="Admin role required")
    if owner not in auth_config().users:
        raise HTTPException(status_code=403, detail="Owner is not authorized")
    return owner
