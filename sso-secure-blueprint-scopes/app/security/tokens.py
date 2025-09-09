import time, httpx
from jose import jwt, JWTError
from functools import lru_cache
from fastapi import Header, HTTPException, Depends, Cookie
from app.config import JWKS_URL, ISSUER, APP_CLIENT_ID

@lru_cache(maxsize=1)
def get_jwks():
    resp = httpx.get(JWKS_URL, timeout=5)
    resp.raise_for_status()
    return resp.json()

def _get_key_for_kid(kid: str):
    jwks = get_jwks()
    for k in jwks.get("keys", []):
        if k.get("kid") == kid:
            return k
    return None

def verify_access_token(token: str):
    # 1) leer header y kid
    try:
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        if not kid:
            raise HTTPException(status_code=401, detail="JWT sin kid")
    except JWTError:
        raise HTTPException(status_code=401, detail="Header JWT inválido")

    # 2) llave por kid (refrescar si no aparece)
    key = _get_key_for_kid(kid)
    if not key:
        get_jwks.cache_clear()
        key = _get_key_for_kid(kid)
        if not key:
            raise HTTPException(status_code=401, detail="kid no encontrado en JWKS")

    # 3) verificar firma y claims
    try:
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=APP_CLIENT_ID,
            issuer=ISSUER,
            options={"verify_at_hash": False},
        )
    except JWTError as e:
        raise HTTPException(status_code=401, detail=f"JWT inválido: {str(e)}")

    if claims.get("token_use") != "access":
        raise HTTPException(status_code=401, detail="Se requiere access token")
    if claims.get("exp", 0) < time.time():
        raise HTTPException(status_code=401, detail="Token expirado")

    return claims

def bearer_token(authorization: str = Header(None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Falta Bearer token")
    return authorization.split(" ", 1)[1]

def current_user(token: str = Depends(bearer_token)):
    return verify_access_token(token)

def extract_access_token(authorization: str = Header(None), access_cookie: str | None = Cookie(default=None, alias="access_token")):
    # Prefer Authorization header; if not present, fall back to HttpOnly cookie 'access_token'
    if authorization and authorization.startswith("Bearer "):
        return authorization.split(" ", 1)[1]
    if access_cookie:
        return access_cookie
    raise HTTPException(status_code=401, detail="Token no provisto")


# --- Authorization helpers ---
from fastapi import Depends

def require_scopes(required: set[str]):
    def dep(user=Depends(current_user)):
        scopes = set((user.get("scope") or "").split())
        if not required.issubset(scopes):
            raise HTTPException(status_code=403, detail="Insufficient scope")
        return user
    return dep

def require_group(group: str):
    def dep(user=Depends(current_user)):
        groups = user.get("cognito:groups", [])
        if group not in groups:
            raise HTTPException(status_code=403, detail="Group required")
        return user
    return dep
