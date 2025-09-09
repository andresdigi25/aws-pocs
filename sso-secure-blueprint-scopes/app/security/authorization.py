from fastapi import Depends, HTTPException
from typing import Iterable, Set
from app.security.tokens import current_user

def _parse_scopes(claims: dict) -> Set[str]:
    raw = claims.get("scope") or claims.get("scp") or ""
    return set(raw.split())

def require_scopes(required: Iterable[str]):
    required_set = set(required)
    def dep(claims: dict = Depends(current_user)):
        scopes = _parse_scopes(claims)
        if not required_set.issubset(scopes):
            raise HTTPException(status_code=403, detail="Insufficient scope")
        return claims
    return dep

def require_any_scope(options: Iterable[str]):
    options_set = set(options)
    def dep(claims: dict = Depends(current_user)):
        scopes = _parse_scopes(claims)
        if scopes.isdisjoint(options_set):
            raise HTTPException(status_code=403, detail="Missing any required scope")
        return claims
    return dep

def require_group(group: str):
    def dep(claims: dict = Depends(current_user)):
        groups = claims.get("cognito:groups", [])
        if group not in groups:
            raise HTTPException(status_code=403, detail=f"Required group: {group}")
        return claims
    return dep
