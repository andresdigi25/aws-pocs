import secrets
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from fastapi import Request, Response

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

def set_csrf_cookie(resp: Response) -> str:
    token = secrets.token_urlsafe(32)
    # No HttpOnly: el frontend debe leerlo y enviarlo en X-CSRF-Token
    resp.set_cookie(
        key="csrf_token",
        value=token,
        max_age=60 * 60,
        httponly=False,
        secure=True,
        samesite="Lax",
        path="/",
    )
    return token

class CSRFMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.method in SAFE_METHODS:
            return await call_next(request)
        # Exigir doble submit cookie si se usan cookies de sesión
        cookie = request.cookies.get("csrf_token")
        header = request.headers.get("X-CSRF-Token")
        if not cookie or cookie != header:
            return JSONResponse(status_code=403, content={"detail": "CSRF token inválido"})
        return await call_next(request)
