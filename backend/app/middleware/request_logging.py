"""Cross-cutting request logging and security headers."""

import logging
from collections import defaultdict
from threading import Lock
import time
from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

logger = logging.getLogger("app.requests")


class AuthRateLimitMiddleware(BaseHTTPMiddleware):
    """Small-process protection for credential endpoints.

    A distributed deployment should replace this with a shared store such as
    Redis; this still prevents accidental local brute-force loops.
    """
    def __init__(self, app, limit: int = 30, window_seconds: int = 60):
        super().__init__(app)
        self.limit = limit
        self.window_seconds = window_seconds
        self._hits: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path in {"/api/auth/login", "/api/auth/register", "/api/auth/refresh"}:
            client = request.client.host if request.client else "unknown"
            now = time.monotonic()
            with self._lock:
                recent = [stamp for stamp in self._hits[client] if now - stamp < self.window_seconds]
                if len(recent) >= self.limit:
                    self._hits[client] = recent
                    return JSONResponse(status_code=429, content={"detail": "Too many authentication attempts. Try again later."}, headers={"Retry-After": str(self.window_seconds)})
                recent.append(now)
                self._hits[client] = recent
        return await call_next(request)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid4()))
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("request_failed request_id=%s method=%s path=%s", request_id, request.method, request.url.path)
            raise
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(self), microphone=(self)"
        logger.info("request_complete request_id=%s method=%s path=%s status=%s duration_ms=%s", request_id, request.method, request.url.path, response.status_code, elapsed_ms)
        return response
