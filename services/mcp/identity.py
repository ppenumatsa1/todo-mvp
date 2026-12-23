import asyncio

import jwt
import msal

from config import Config


class AuthError(Exception):
    def __init__(self, code: str = "invalid_token"):
        self.code = code


class AuthUnavailable(Exception):
    pass


class Identity:
    def __init__(self, config: Config):
        self.config = config
        self.issuer = f"https://login.microsoftonline.com/{config.tenant}/v2.0"
        self.keys = jwt.PyJWKClient(
            f"https://login.microsoftonline.com/{config.tenant}/discovery/v2.0/keys",
            timeout=10,
        )

    def _validate(self, token: str) -> None:
        try:
            key = self.keys.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                key.key,
                algorithms=["RS256"],
                audience=self.config.client_id,
                issuer=self.issuer,
                options={"require": ["exp", "iss", "aud", "tid", "oid", "scp", "azp"]},
            )
        except (jwt.PyJWKClientConnectionError, jwt.PyJWKSetError) as exc:
            raise AuthUnavailable() from exc
        except (jwt.PyJWKClientError, jwt.InvalidTokenError) as exc:
            raise AuthError() from exc
        if (
            claims.get("tid") != self.config.tenant
            or claims.get("ver") != "2.0"
            or not isinstance(claims.get("oid"), str)
            or not claims["oid"]
            or claims.get("azp") not in self.config.allowed_clients
            or not isinstance(claims.get("scp"), str)
        ):
            raise AuthError()
        if self.config.required_scope not in claims["scp"].split():
            raise AuthError("insufficient_scope")

    async def validate(self, token: str) -> None:
        await asyncio.to_thread(self._validate, token)

    def _exchange(self, assertion: str) -> str:
        client = msal.ConfidentialClientApplication(
            self.config.client_id,
            authority=f"https://login.microsoftonline.com/{self.config.tenant}",
            client_credential={
                "private_key": self.config.private_key,
                "thumbprint": self.config.thumbprint,
            },
        )
        result = client.acquire_token_on_behalf_of(
            user_assertion=assertion, scopes=[self.config.api_scope]
        )
        token = result.get("access_token")
        if not isinstance(token, str) or not token:
            raise RuntimeError("Delegated exchange failed")
        return token

    async def exchange(self, assertion: str) -> str:
        return await asyncio.to_thread(self._exchange, assertion)
