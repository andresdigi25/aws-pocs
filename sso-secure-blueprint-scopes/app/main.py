from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.middlewares.audit import AccessLogMiddleware
from app.security.csrf import CSRFMiddleware
from app.routes.auth import router as auth_router
from app.routes.account import router as account_router
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from fastapi import Response

ALLOWED_ORIGINS = [
    # agrega tus frontends aquí
    "http://localhost:3000",
    "http://localhost:4200",
]

app = FastAPI(title="SSO Secure Blueprint")

# Middlewares
app.add_middleware(AccessLogMiddleware)
app.add_middleware(CSRFMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET","POST","PUT","DELETE","OPTIONS"],
    allow_headers=["Authorization","Content-Type","X-CSRF-Token"],
)

# Routers
app.include_router(auth_router)
app.include_router(account_router)

# Metrics
@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
