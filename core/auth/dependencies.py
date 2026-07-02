"""Authentication and authorization FastAPI dependencies.

Two auth paths
--------------
Bearer JWT         → user-facing routes. Use get_current_user or require_role.
X-API-Key header   → service-to-service routes. Use require_api_key_or_jwt.

The API key is compared with constant-time comparison (hmac.compare_digest)
to prevent timing attacks. It must be set in settings as API_KEY.

Usage
-----
    # User routes — Bearer JWT only
    user = Depends(get_current_user)
    _    = Depends(require_role("admin", "super_admin"))

    # Service routes — accepts either X-API-Key OR Bearer JWT
    _    = Depends(require_api_key_or_jwt)
"""

import hmac

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import ExpiredSignatureError
from jwt import PyJWTError as JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from core.auth.security import decode_token
from core.http.exceptions import ForbiddenException, UnauthorizedException
from db.deps import get_db
from src.account.repositories.account import AccountRepository

bearer_scheme = HTTPBearer(auto_error=False)


# ── Bearer JWT (user auth) ────────────────────────────────────────────────────

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Validate Bearer JWT. Returns the token payload on success."""
    if not credentials:
        raise UnauthorizedException()
    try:
        payload = decode_token(credentials.credentials)
    except ExpiredSignatureError:
        raise UnauthorizedException("Token expired")
    except JWTError:
        raise UnauthorizedException()

    account = await AccountRepository(db).get_by_uid(payload.get("sub"))
    if not account or not account.active:
        raise UnauthorizedException()

    return payload


def require_role(*roles: str):
    """Dependency factory — restrict a route to specific roles.

    Example:
        _ = Depends(require_role("admin", "super_admin"))
    """
    async def _check(user: dict = Depends(get_current_user)) -> dict:
        if user.get("role") not in roles:
            raise ForbiddenException()
        return user
    return _check


# ── X-API-Key OR Bearer JWT (service auth) ───────────────────────────────────

async def require_api_key_or_jwt(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Accept either an X-API-Key header or a Bearer JWT.

    Use this on internal/service-to-service routes that must also be reachable
    by human users with a JWT.

    API key auth returns role="service" — account permissions do not apply.
    """
    api_key = request.headers.get("X-API-Key")
    if api_key:
        stored = get_settings().API_KEY
        # Constant-time comparison prevents timing attacks
        if stored and hmac.compare_digest(api_key, stored):
            return {"role": "service", "sub": "service", "auth_type": "api_key"}
        raise UnauthorizedException()
    return await get_current_user(credentials, db)
