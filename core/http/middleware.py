"""Request logging middleware — single place for all HTTP-level logging.

Rules
-----
- 2xx / 3xx  → INFO:    method, path, status, duration only (no body — response may contain PII)
- 4xx / 5xx  → WARNING: method, path, status, duration + masked request body + masked headers

Nothing else in the codebase should log request/response context.
Exception handlers log the application-level reason (the "why"); this middleware
logs the HTTP context (the "what was requested").
"""

import json
import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("api.request")

_SENSITIVE_PARAMS   = frozenset({"token", "password", "secret", "key", "api_key"})
_SENSITIVE_HEADERS  = frozenset({"authorization", "x-api-key", "cookie", "set-cookie", "x-api-secret"})
_SENSITIVE_BODY_KEYS = frozenset({"password", "secret", "token", "api_key", "key", "access_token", "refresh_token"})


def _safe_path(request: Request) -> str:
    params = dict(request.query_params)
    if not params:
        return request.url.path
    sanitized = {k: "***" if k.lower() in _SENSITIVE_PARAMS else v for k, v in params.items()}
    return request.url.path + "?" + "&".join(f"{k}={v}" for k, v in sanitized.items())


def _mask_headers(request: Request) -> str:
    return "\n".join(
        f"  {name}: {'***' if name.lower() in _SENSITIVE_HEADERS else value}"
        for name, value in request.headers.items()
    )


def _mask_body(body_bytes: bytes) -> str:
    if not body_bytes:
        return "<empty>"
    try:
        parsed = json.loads(body_bytes)
        if isinstance(parsed, dict):
            masked = {k: "***" if k.lower() in _SENSITIVE_BODY_KEYS else v for k, v in parsed.items()}
            return json.dumps(masked)
        return json.dumps(parsed)
    except Exception:
        return body_bytes.decode(errors="replace")[:300]


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        # Pre-read JSON body before routing so it's available for error logging.
        # Starlette caches the result in request._body — no double-consume risk.
        # Skip for file uploads (multipart) to avoid buffering large payloads.
        body_bytes = b""
        if "application/json" in request.headers.get("content-type", ""):
            body_bytes = await request.body()

        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000

        path = _safe_path(request)
        status = response.status_code

        if status < 400:
            logger.info("%s %s -> %d (%.1fms)", request.method, path, status, duration_ms)
        else:
            logger.warning(
                "%s %s -> %d (%.1fms)\n  body: %s\n  headers:\n%s",
                request.method,
                path,
                status,
                duration_ms,
                _mask_body(body_bytes),
                _mask_headers(request),
            )

        return response
