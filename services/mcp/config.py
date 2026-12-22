import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from cryptography.hazmat.primitives.serialization import load_pem_private_key


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError(f"{name} is required")
    return value


def _url(name: str) -> str:
    value = _required(name).rstrip("/")
    parts = urlsplit(value)
    if (
        not parts.hostname
        or parts.username
        or parts.password
        or parts.query
        or parts.fragment
        or (
            parts.scheme != "https"
            and not (
                parts.scheme == "http"
                and parts.hostname in ("localhost", "127.0.0.1", "::1")
            )
        )
    ):
        raise ValueError(f"{name} must be HTTPS, except on loopback")
    return value


@dataclass(frozen=True)
class Config:
    tenant: str
    client_id: str
    allowed_clients: tuple[str, ...]
    required_scope: str
    private_key: str = field(repr=False)
    thumbprint: str
    api_base_url: str
    api_scope: str
    public_url: str
    port: int


def load_config() -> Config:
    tenant = str(UUID(_required("ENTRA_TENANT_ID")))
    client_id = str(UUID(_required("ENTRA_CLIENT_ID")))
    allowed_clients = tuple(
        str(UUID(item.strip()))
        for item in _required("ENTRA_ALLOWED_CLIENT_IDS").split(",")
    )
    scope = os.environ.get("ENTRA_REQUIRED_SCOPE", "access_as_user").strip()
    if not re.fullmatch(r"[\w.-]+", scope):
        raise ValueError("Invalid ENTRA_REQUIRED_SCOPE")
    thumbprint = _required("ENTRA_CLIENT_CERTIFICATE_THUMBPRINT").replace(":", "")
    if not re.fullmatch(r"[a-fA-F0-9]{40}", thumbprint):
        raise ValueError("Invalid certificate SHA-1 thumbprint")
    api_scope = _required("API_SCOPE")
    if not re.fullmatch(r"api://[^/\s]+/[^/\s]+", api_scope):
        raise ValueError("Invalid API_SCOPE")
    api_client_id = str(UUID(api_scope.removeprefix("api://").split("/")[0]))
    if api_client_id == client_id:
        raise ValueError("API_SCOPE must target a separate API application")
    private_key = Path(_required("ENTRA_CLIENT_CERTIFICATE_PATH")).read_text()
    if not isinstance(
        load_pem_private_key(private_key.encode(), password=None), RSAPrivateKey
    ):
        raise ValueError(
            "Certificate credential must contain an unencrypted RSA private key"
        )
    public_url = _url("MCP_PUBLIC_URL")
    if urlsplit(public_url).path != "/mcp":
        raise ValueError("MCP_PUBLIC_URL must end in /mcp")
    port = int(os.environ.get("PORT", "3000"))
    if not 1 <= port <= 65535:
        raise ValueError("Invalid PORT")
    return Config(
        tenant=tenant,
        client_id=client_id,
        allowed_clients=allowed_clients,
        required_scope=scope,
        private_key=private_key,
        thumbprint=thumbprint,
        api_base_url=_url("API_BASE_URL"),
        api_scope=api_scope,
        public_url=public_url,
        port=port,
    )
