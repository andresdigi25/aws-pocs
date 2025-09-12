import time
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from app.security.logging_utils import get_client_ip, get_user_agent, new_request_id, jlog

class AccessLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        rid = new_request_id()
        start = time.perf_counter()
        request.state.request_id = rid
        ip = get_client_ip(request)
        ua = get_user_agent(request)
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            dur_ms = int((time.perf_counter() - start) * 1000)
            jlog(
                ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                event="http_access",
                request_id=rid,
                method=request.method,
                path=str(request.url.path),
                status=status,
                latency_ms=dur_ms,
                ip=ip,
                user_agent=ua,
            )
