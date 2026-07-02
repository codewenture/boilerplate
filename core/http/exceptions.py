"""Exception hierarchy and FastAPI exception handlers.

Client-facing messages
----------------------
- 401 / 403   Generic ("Unauthorized", "Forbidden") — never expose the real reason to the client.
              The real reason is logged server-side. Prevents auth-probing attacks.
- 404 / 409   Specific — safe to expose, not a security concern.
- 422          Returns validation error details so the client knows what to fix.
- 500          Always "Something went wrong" — never expose internals.

Logging responsibility
----------------------
This module logs the APPLICATION reason (why did this fail?).
RequestLoggingMiddleware logs the HTTP context (what was requested, what headers).
Keep these two concerns separate — do not log request body/headers here.
"""

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError

from core.http.response import ApiResponse

logger = logging.getLogger(__name__)


# ── Exception classes ─────────────────────────────────────────────────────────

class AppException(Exception):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(self.message)

    @classmethod
    def raise_if(cls, condition: bool | None, message: str = "") -> None:
        if condition:
            raise cls(message) if message else cls()

    @classmethod
    def raise_unless(cls, condition: bool | None, message: str = "") -> None:
        if not condition:
            raise cls(message) if message else cls()


class UnauthorizedException(AppException):
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(401, message)


class ForbiddenException(AppException):
    def __init__(self, message: str = "Forbidden"):
        super().__init__(403, message)


class NotFoundException(AppException):
    def __init__(self, message: str = "Not found"):
        super().__init__(404, message)


class ConflictException(AppException):
    def __init__(self, message: str = "Conflict"):
        super().__init__(409, message)


class BadRequestException(AppException):
    def __init__(self, message: str = "Bad request"):
        super().__init__(400, message)


class ValidationException(AppException):
    def __init__(self, message: str = "Validation error"):
        super().__init__(422, message)


# ── Error code map ────────────────────────────────────────────────────────────

_CODE_MAP = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
}

# Auth errors use generic client messages — real reason goes to logs only.
_GENERIC_CLIENT_MSG = {
    401: "Unauthorized",
    403: "Forbidden",
}


# ── Handlers ──────────────────────────────────────────────────────────────────

def register_exception_handlers(app: FastAPI) -> None:

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        code = _CODE_MAP.get(exc.status_code, "ERROR")
        # Log real reason server-side regardless of what we tell the client.
        logger.warning(
            "%s %s %d — %s",
            request.method, request.url.path, exc.status_code, exc.message,
        )
        # For auth errors: return generic message to client to prevent probing.
        client_msg = _GENERIC_CLIENT_MSG.get(exc.status_code, exc.message)
        return ApiResponse.error(code, client_msg, exc.status_code)

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        code = _CODE_MAP.get(exc.status_code, "ERROR")
        logger.warning(
            "%s %s %d — %s",
            request.method, request.url.path, exc.status_code, exc.detail,
        )
        client_msg = _GENERIC_CLIENT_MSG.get(exc.status_code, str(exc.detail))
        return ApiResponse.error(code, client_msg, exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        # Log the validation errors (the "why") — middleware already logged request context.
        logger.warning(
            "%s %s 422 — validation errors: %s",
            request.method,
            request.url.path,
            [{"loc": e["loc"], "type": e["type"], "msg": e["msg"]} for e in exc.errors()],
        )
        return ApiResponse.error("VALIDATION_ERROR", "Invalid request", 422, details=exc.errors())

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        # Log full traceback server-side — never expose to client.
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return ApiResponse.error("INTERNAL_ERROR", "Something went wrong", 500)
