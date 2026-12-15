"""Anonymous visitor identity.

Each browser gets a random token in an HttpOnly cookie. Stored data is keyed by
a hash of that token, so the database and logs never hold the token itself, and
a user ID sent by a client is never trusted.
"""

from __future__ import annotations

import hashlib
import re
import secrets

from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

COOKIE_NAME = "arthsetu_visitor"
COOKIE_MAX_AGE_SECONDS = 30 * 24 * 60 * 60
_TOKEN_RE = re.compile(r"[A-Za-z0-9_-]{43}")


def visitor_id(token: str) -> str:
    """Return the storage key for a visitor token."""
    return "v_" + hashlib.sha256(token.encode()).hexdigest()[:32]


def _is_https(request: Request) -> bool:
    forwarded = request.headers.get("x-forwarded-proto", "").split(",")[0].strip()
    return (forwarded or request.url.scheme) == "https"


class VisitorMiddleware:
    """Set ``request.state.user_id`` on API requests and issue the cookie when needed."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope.get("path", "").startswith("/api/"):
            await self.app(scope, receive, send)
            return

        request = Request(scope)
        token = request.cookies.get(COOKIE_NAME, "")
        is_new = not _TOKEN_RE.fullmatch(token)
        if is_new:
            token = secrets.token_urlsafe(32)
        scope.setdefault("state", {})["user_id"] = visitor_id(token)

        async def send_with_cookie(message: Message) -> None:
            if is_new and message["type"] == "http.response.start":
                cookie = (
                    f"{COOKIE_NAME}={token}; Path=/api; Max-Age={COOKIE_MAX_AGE_SECONDS}; "
                    "HttpOnly; SameSite=Lax"
                )
                if _is_https(request):
                    cookie += "; Secure"
                message["headers"] = [*message.get("headers", []), (b"set-cookie", cookie.encode())]
            await send(message)

        await self.app(scope, receive, send_with_cookie)
