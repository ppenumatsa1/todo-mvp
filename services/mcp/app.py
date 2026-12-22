from urllib.parse import urlsplit

import httpx
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.types import ASGIApp, Receive, Scope, Send

from config import Config
from identity import AuthError, AuthUnavailable, Identity
from tools import assertion_var, create_server


class AuthMiddleware:
    def __init__(self, app: ASGIApp, config: Config, identity: Identity):
        self.app, self.config, self.identity = app, config, identity
        parts = urlsplit(config.public_url)
        self.metadata_url = (
            f"{parts.scheme}://{parts.netloc}/.well-known/oauth-protected-resource/mcp"
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] != "/mcp":
            await self.app(scope, receive, send)
            return
        request = Request(scope, receive)
        origin = request.headers.get("origin")
        if origin and origin not in ("http://127.0.0.1:6274", "http://localhost:6274"):
            await JSONResponse({"error": "invalid_origin"}, status_code=403)(
                scope, receive, send
            )
            return
        authorization = request.headers.get("authorization", "")
        parts = authorization.split()
        token = parts[1] if len(parts) == 2 and parts[0].lower() == "bearer" else ""
        error = ""
        if not token:
            error = "invalid_token"
        else:
            try:
                await self.identity.validate(token)
            except AuthError as exc:
                error = exc.code
            except AuthUnavailable:
                await JSONResponse(
                    {"error": "temporarily_unavailable"}, status_code=503
                )(scope, receive, send)
                return
        if error:
            challenge = f'Bearer resource_metadata="{self.metadata_url}"'
            if token:
                challenge += f', error="{error}"'
            status = 403 if error == "insufficient_scope" else 401
            if status == 403:
                challenge += f', scope="api://{self.config.client_id}/{self.config.required_scope}"'
            await JSONResponse(
                {"error": error},
                status_code=status,
                headers={"WWW-Authenticate": challenge},
            )(scope, receive, send)
            return
        context = assertion_var.set(token)
        try:
            await self.app(scope, receive, send)
        finally:
            assertion_var.reset(context)


def create_app(
    config: Config,
    identity: Identity | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> ASGIApp:
    identity = identity or Identity(config)
    mcp = create_server(config, identity, transport)
    app = mcp.streamable_http_app()

    async def metadata(_request: Request) -> JSONResponse:
        return JSONResponse(
            {
                "resource": config.public_url,
                "authorization_servers": [
                    f"https://login.microsoftonline.com/{config.tenant}/v2.0"
                ],
                "scopes_supported": [
                    f"api://{config.client_id}/{config.required_scope}"
                ],
                "bearer_methods_supported": ["header"],
            }
        )

    async def health(_request: Request) -> JSONResponse:
        return JSONResponse({"status": "ok"})

    app.routes.insert(0, Route("/.well-known/oauth-protected-resource/mcp", metadata))
    app.routes.insert(0, Route("/.well-known/oauth-protected-resource", metadata))
    app.routes.insert(0, Route("/health", health))
    app.add_middleware(AuthMiddleware, config=config, identity=identity)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:6274", "http://localhost:6274"],
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "Accept",
            "MCP-Protocol-Version",
        ],
        expose_headers=["WWW-Authenticate"],
    )
    return app


def main() -> None:
    import logging

    import uvicorn

    from config import load_config

    try:
        config = load_config()
        app = create_app(config)
    except (ValueError, OSError):
        raise SystemExit(
            "Invalid MCP configuration; check environment variables and certificate mount."
        ) from None
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("msal").setLevel(logging.WARNING)
    uvicorn.run(
        app, host="0.0.0.0", port=config.port, access_log=False, log_level="warning"
    )


if __name__ == "__main__":
    main()
