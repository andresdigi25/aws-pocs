import time
from fastapi import APIRouter, Request, Depends, HTTPException
import boto3
from botocore.exceptions import ClientError
from app.config import AWS_REGION
from app.security.logging_utils import jlog, get_client_ip, get_user_agent
from app.security.tokens import current_user, extract_access_token
from app.security.authorization import require_scopes, require_group
from app.metrics.prom import password_change_total

router = APIRouter(prefix="/account", tags=["account"])
cognito = boto3.client("cognito-idp", region_name=AWS_REGION)

@router.post("/change-password")
def change_password_route(
    request: Request,
    body: dict,
    _=Depends(require_scopes({"users.password.write"})),
    user=Depends(current_user),
    access_token: str = Depends(extract_access_token),
):
    ip = get_client_ip(request)
    ua = get_user_agent(request)
    rid = getattr(request.state, "request_id", "-")

    try:
        cognito.change_password(
            PreviousPassword=body["old_password"],
            ProposedPassword=body["new_password"],
            AccessToken=access_token,
        )
    except ClientError:
        password_change_total.labels(result="failed").inc()
        jlog(ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             event="password_change_failed",
             request_id=rid, username=user.get("username", user.get("sub")),
             ip=ip, user_agent=ua, reason="bad_old_password_or_policy")
        raise HTTPException(status_code=400, detail="No se pudo cambiar la contraseña")

    password_change_total.labels(result="success").inc()
    jlog(ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
         event="password_change_success",
         request_id=rid, username=user.get("username", user.get("sub")),
         ip=ip, user_agent=ua)
    return {"ok": True}

# MFA TOTP - asociación y verificación (requiere access token válido)
@router.post("/mfa/totp/associate")
def mfa_totp_associate(access_token: str = Depends(extract_access_token)):
    out = cognito.associate_software_token(AccessToken=access_token)
    # Devuelve el SecretCode (base32) para que el frontend genere QR
    return {"secret": out.get("SecretCode")}

@router.post("/mfa/totp/verify")
def mfa_totp_verify(body: dict, access_token: str = Depends(extract_access_token)):
    out = cognito.verify_software_token(
        AccessToken=access_token,
        UserCode=body["code"],
        FriendlyDeviceName=body.get("device_name", "auth-app"),
    )
    return {"status": out.get("Status")}


@router.get("/admin/ping")
def admin_ping(_=Depends(require_group("admin")), user=Depends(current_user)):
    return {"ok": True, "user": user.get("username", user.get("sub")), "role": "admin"}
