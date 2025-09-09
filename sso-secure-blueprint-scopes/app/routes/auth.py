import time
import os
import boto3
from botocore.exceptions import ClientError
from fastapi import APIRouter, Request, Response, HTTPException, Depends, Cookie
from app.config import AWS_REGION, APP_CLIENT_ID, APP_CLIENT_SECRET, ACCESS_TOKEN_MINUTES, REFRESH_TOKEN_MINUTES
from app.security.bruteforce import is_locked, register_failure, reset_failures, failures_count
from app.security.logging_utils import jlog, get_client_ip, get_user_agent
from app.security.cookies import set_cookie, delete_cookie
from app.security.csrf import set_csrf_cookie
from app.security.tokens import verify_access_token
from app.metrics.prom import logins_total, logins_latency

router = APIRouter(prefix="/auth", tags=["auth"])
cognito = boto3.client("cognito-idp", region_name=AWS_REGION)

def _secret_hash(username: str) -> str | None:
    # Si tu App Client tiene secret, implementa el cálculo de SECRET_HASH (HmacSHA256)
    # Aquí devolvemos None por simplicidad
    return None

@router.post("/login")
def login(request: Request, response: Response, body: dict):
    username = body["username"]
    password = body["password"]
    ip = get_client_ip(request)
    ua = get_user_agent(request)
    rid = getattr(request.state, "request_id", "-")

    if is_locked(username):
        jlog(ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             event="login_blocked", request_id=rid, username=username, ip=ip, user_agent=ua, reason="locked_out")
        raise HTTPException(status_code=429, detail="Usuario temporalmente bloqueado")

    with logins_latency.time():
        try:
            params = {
                "UserPoolId": None,  # Solo para admin_initiate_auth
            }
            # ADMIN_USER_PASSWORD_AUTH para façade (recomendado si tu backend centraliza login)
            resp = cognito.admin_initiate_auth(
                UserPoolId=os.environ.get("COGNITO_USER_POOL_ID"),
                ClientId=APP_CLIENT_ID,
                AuthFlow="ADMIN_USER_PASSWORD_AUTH",
                AuthParameters={
                    "USERNAME": username,
                    "PASSWORD": password,
                    **({"SECRET_HASH": _secret_hash(username)} if APP_CLIENT_SECRET else {})
                },
            )
        except ClientError:
            register_failure(username)
            logins_total.labels(result="failed").inc()
            jlog(ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                 event="login_failed", request_id=rid, username=username, ip=ip, user_agent=ua,
                 reason="bad_credentials", failures=failures_count(username))
            raise HTTPException(status_code=401, detail="Credenciales inválidas")

    chal = resp.get("ChallengeName")
    if chal:
        jlog(ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             event="login_challenge", request_id=rid, username=username, ip=ip, user_agent=ua,
             challenge=chal)
        return {"challenge": chal, "session": resp["Session"]}

    reset_failures(username)
    tokens = resp["AuthenticationResult"]
    access = tokens["AccessToken"]
    refresh = tokens.get("RefreshToken")

    set_cookie(response, "access_token", access, minutes=ACCESS_TOKEN_MINUTES)
    if refresh:
        set_cookie(response, "refresh_token", refresh, minutes=REFRESH_TOKEN_MINUTES)
    csrf = set_csrf_cookie(response)

    logins_total.labels(result="success").inc()
    jlog(ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
         event="login_success", request_id=rid, username=username, ip=ip, user_agent=ua)
    return {"ok": True, "csrf": csrf}

@router.post("/refresh")
def refresh(request: Request, response: Response, refresh_token: str | None = Cookie(default=None, alias="refresh_token")):
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token no provisto")
    try:
        out = cognito.initiate_auth(
            ClientId=APP_CLIENT_ID,
            AuthFlow="REFRESH_TOKEN_AUTH",
            AuthParameters={"REFRESH_TOKEN": refresh_token},
        )
    except ClientError:
        # Aquí podrías marcar el refresh como revocado en una blacklist persistente
        raise HTTPException(status_code=401, detail="No se pudo refrescar")

    tokens = out.get("AuthenticationResult") or {}
    new_access = tokens.get("AccessToken")
    new_refresh = tokens.get("RefreshToken")

    # Rotación si viene nuevo refresh
    if new_refresh and new_refresh != refresh_token:
        # TODO: agregar a blacklist el refresh anterior
        set_cookie(response, "refresh_token", new_refresh, minutes=REFRESH_TOKEN_MINUTES)

    if new_access:
        set_cookie(response, "access_token", new_access, minutes=ACCESS_TOKEN_MINUTES)

    csrf = set_csrf_cookie(response)
    return {"ok": True, "csrf": csrf}

@router.post("/logout")
def logout(response: Response, refresh_token: str | None = Cookie(default=None, alias="refresh_token")):
    # Aquí podrías agregar el refresh_token a una blacklist
    delete_cookie(response, "access_token")
    delete_cookie(response, "refresh_token")
    delete_cookie(response, "csrf_token")
    return {"ok": True}

# --- Challenges ---

@router.post("/challenge/new-password")
def challenge_new_password(request: Request, response: Response, body: dict):
    session = body["session"]
    username = body["username"]
    new_password = body["new_password"]
    out = cognito.respond_to_auth_challenge(
        ClientId=APP_CLIENT_ID,
        ChallengeName="NEW_PASSWORD_REQUIRED",
        Session=session,
        ChallengeResponses={
            "USERNAME": username,
            "NEW_PASSWORD": new_password,
        },
    )
    if "ChallengeName" in out:
        return {"challenge": out["ChallengeName"], "session": out["Session"]}
    tokens = out["AuthenticationResult"]
    set_cookie(response, "access_token", tokens["AccessToken"], minutes=ACCESS_TOKEN_MINUTES)
    if tokens.get("RefreshToken"):
        set_cookie(response, "refresh_token", tokens["RefreshToken"], minutes=REFRESH_TOKEN_MINUTES)
    csrf = set_csrf_cookie(response)
    return {"ok": True, "csrf": csrf}

@router.post("/challenge/sms-mfa")
def challenge_sms_mfa(request: Request, response: Response, body: dict):
    session = body["session"]
    username = body["username"]
    code = body["code"]
    out = cognito.respond_to_auth_challenge(
        ClientId=APP_CLIENT_ID,
        ChallengeName="SMS_MFA",
        Session=session,
        ChallengeResponses={
            "USERNAME": username,
            "SMS_MFA_CODE": code,
        },
    )
    tokens = out["AuthenticationResult"]
    set_cookie(response, "access_token", tokens["AccessToken"], minutes=ACCESS_TOKEN_MINUTES)
    if tokens.get("RefreshToken"):
        set_cookie(response, "refresh_token", tokens["RefreshToken"], minutes=REFRESH_TOKEN_MINUTES)
    csrf = set_csrf_cookie(response)
    return {"ok": True, "csrf": csrf}
