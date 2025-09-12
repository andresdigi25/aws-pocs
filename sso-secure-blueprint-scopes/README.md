# SSO Secure Blueprint (FastAPI + Amazon Cognito)

Este proyecto es un **blueprint** seguro basado en tu repo `single-sign-on`, con mejoras:
1) Validación local de JWT (JWKS + kid, iss, aud, exp, token_use)
2) Cookies seguras (HttpOnly, Secure, SameSite)
3) Protección CSRF (doble submit cookie)
4) Scopes / Grupos (autorización fina)
5) Rate limiting & anti-brute-force (por IP y por usuario)
6) MFA y retos (NEW_PASSWORD_REQUIRED, SMS_MFA, SOFTWARE_TOKEN_MFA)
7) Auditoría / access logs (request_id, latencia, IP, UA)
8) Refresh tokens con rotación + revocación
9) Logout con revocación
10) MFA/TOTP activable por usuario
11) Logging avanzado + métricas Prometheus

> Nota: este blueprint asume **AWS Cognito** como IdP. Las llamadas a Cognito requieren configurar variables de entorno y credenciales AWS (por ejemplo con un IAM Role en la ejecución).

## Estructura

```
app/
  __init__.py
  main.py
  config.py
  routes/
    __init__.py
    auth.py
    account.py
  middlewares/
    __init__.py
    audit.py
  security/
    __init__.py
    bruteforce.py
    cookies.py
    csrf.py
    logging_utils.py
    tokens.py
  metrics/
    __init__.py
    prom.py
requirements.txt
docker-compose.yml
```

## Variables de entorno requeridas

- `AWS_REGION` (ej. `us-east-1`)
- `COGNITO_USER_POOL_ID`
- `COGNITO_APP_CLIENT_ID` (para backend/façade)
- `COGNITO_APP_CLIENT_SECRET` (opcional si es confidential client)
- `TRUSTED_PROXY_HOPS` (opcional; por defecto 1)
- `ACCESS_TOKEN_MINUTES` (default 10)
- `REFRESH_TOKEN_MINUTES` (default 1440)

## Cómo correr localmente

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export AWS_REGION=us-east-1
export COGNITO_USER_POOL_ID=us-east-1_XXXXXXX
export COGNITO_APP_CLIENT_ID=XXXXXXXXXXXX

uvicorn app.main:app --reload
```

## Endpoints relevantes

- `POST /auth/login` → inicio de sesión (devuelve cookies + CSRF)
- `POST /auth/refresh` → usa refresh cookie, rota refresh
- `POST /auth/logout` → borra cookies, revoca refresh local
- `POST /auth/challenge/new-password`
- `POST /auth/challenge/sms-mfa`
- `POST /auth/mfa/totp/associate` (con access token válido)
- `POST /auth/mfa/totp/verify` (con access token válido)
- `POST /account/change-password` (requiere access token + CSRF si cookies)
- `GET /metrics` → Prometheus

## Notas
- Este blueprint **no loguea credenciales ni tokens**.
- Para producción, usa **Redis** para listas de revocación y anti-bruteforce.
- Considera API Gateway/Lambda Authorizer para validar JWT antes de llegar al servicio.


## Configurar Resource Server & Scopes en Cognito

1. En tu **User Pool**, ve a **App Integration → Resource servers** y crea uno, por ejemplo:
   - **Identifier**: `api://sso`
   - **Scopes**: `users.password.write`, `users.read`, `orders.read`, `orders.write`, etc.

2. En **App client** (el que usan tus SPAs/servicios), habilita los **scopes** que podrá solicitar.

3. Al autenticar, asegura que el **access token** incluya el claim `scope` con los valores necesarios.

4. En este proyecto:
   - `POST /account/change-password` exige el scope `users.password.write`.
   - `GET /account/admin/ping` exige pertenecer al grupo `admin` (`cognito:groups`).

