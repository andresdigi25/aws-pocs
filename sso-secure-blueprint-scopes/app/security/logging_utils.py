import json, uuid, logging
from fastapi import Request
from app.config import TRUSTED_PROXY_HOPS

logger = logging.getLogger("sso")
logger.setLevel(logging.INFO)
if not logger.handlers:
    h = logging.StreamHandler()
    h.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(h)

def get_client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        parts = [p.strip() for p in xff.split(",") if p.strip()]
        if parts:
            idx = max(0, len(parts) - 1 - TRUSTED_PROXY_HOPS)
            return parts[idx]
    # fallback
    return request.client.host if request.client else "-"

def get_user_agent(request: Request) -> str:
    return request.headers.get("user-agent", "-")

def new_request_id() -> str:
    return uuid.uuid4().hex

def jlog(**kv):
    logger.info(json.dumps(kv, ensure_ascii=False))
