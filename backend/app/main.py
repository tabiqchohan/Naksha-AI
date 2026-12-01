import logging
import os
import threading
import time
import uuid
from decimal import Decimal

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import engine, get_db
from app.models import project_models, user_models, monetization_models
from app.models.monetization_models import PlanCatalog
from app.routers import auth, payments, plans, projects, collaboration, admin
from app.services import operational_monitoring as ops

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper())
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="NakshaAI - AI-Powered Architectural Floor Plan & Building Map Generator with 2D/3D, Material Estimation, DXF/PDF Export, Auth, Credits & Monetization"
)

_auth_rate_paths = {
    f"{settings.API_V1_STR}/auth/login",
    f"{settings.API_V1_STR}/auth/register",
    f"{settings.API_V1_STR}/auth/password-reset/request",
}
_rate_buckets: dict[tuple[str, str], tuple[float, int]] = {}
_rate_lock = threading.Lock()


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning("Validation error request_id=%s path=%s", getattr(request.state, "request_id", None), request.url.path)
    return JSONResponse(status_code=422, content={"detail": "Invalid request payload.", "code": "VALIDATION_ERROR"})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", "unknown")
    logger.exception("Unhandled error request_id=%s path=%s", request_id, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error.", "request_id": request_id})


@app.middleware("http")
async def security_headers_and_rate_limit(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
    request.state.request_id = request_id
    path = request.url.path
    client = request.client.host if request.client else "unknown"
    now = time.time()

    content_length = request.headers.get("content-length")
    if content_length and content_length.isdigit() and int(content_length) > settings.MAX_REQUEST_BODY_BYTES:
        return JSONResponse(status_code=413, content={"detail": "Request body too large.", "request_id": request_id})

    limit = settings.RATE_LIMIT_AUTH_PER_MINUTE if (request.method == "POST" and path in _auth_rate_paths) else settings.RATE_LIMIT_API_PER_MINUTE
    bucket_key = (client, "auth" if path in _auth_rate_paths else "api")
    with _rate_lock:
        window_start, count = _rate_buckets.get(bucket_key, (now, 0))
        if now - window_start >= 60:
            window_start, count = now, 0
        count += 1
        _rate_buckets[bucket_key] = (window_start, count)
        if len(_rate_buckets) > 5000:
            cutoff = now - 120
            for key, (started, _) in list(_rate_buckets.items()):
                if started < cutoff:
                    _rate_buckets.pop(key, None)
    if count > limit:
        return JSONResponse(status_code=429, content={"detail": "Too many requests. Please try again later.", "request_id": request_id}, headers={"Retry-After": "60"})

    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    ops.record_http_request(response.status_code, elapsed_ms)
    response.headers.setdefault("X-Request-ID", request_id)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault("Cross-Origin-Resource-Policy", "same-site")
    if settings.is_production:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if path.startswith(settings.API_V1_STR) or path in {"/", "/health"}:
        logger.info("request_id=%s method=%s path=%s status=%s ms=%s", request_id, request.method, path, response.status_code, elapsed_ms)
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"https://(naksha-ai(?:-[a-z0-9-]+)?\.vercel\.app)",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-Idempotency-Key"],
)


def _ensure_transaction_columns():
    """create_all does not alter existing tables; add new columns safely."""
    try:
        insp = inspect(engine)
        if "transactions" not in insp.get_table_names():
            return
        cols = {c["name"] for c in insp.get_columns("transactions")}
        if "gateway_ref" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE transactions ADD COLUMN gateway_ref VARCHAR"))
    except Exception:
        pass


def _ensure_user_columns():
    """create_all does not alter existing user tables; add auth token columns safely."""
    try:
        insp = inspect(engine)
        if "users" not in insp.get_table_names():
            return
        cols = {c["name"] for c in insp.get_columns("users")}
        additions = {
            "reset_token_hash": "VARCHAR",
            "reset_token_expires": "TIMESTAMP",
            "verification_token_hash": "VARCHAR",
            "verification_token_expires": "TIMESTAMP",
            "is_verified": "BOOLEAN DEFAULT FALSE",
            "is_admin": "BOOLEAN DEFAULT FALSE",
        }
        with engine.begin() as conn:
            for name, ddl in additions.items():
                if name not in cols:
                    conn.execute(text(f"ALTER TABLE users ADD COLUMN {name} {ddl}"))
    except Exception:
        logger.exception("User table migration failed")


def _check_production_secrets():
    if not settings.is_production:
        return
    if not settings.BACKEND_CORS_ORIGINS:
        logger.warning("BACKEND_CORS_ORIGINS is not set; using FRONTEND_URL for CORS.")


def _ensure_plan_catalog():
    try:
        with Session(engine) as session:
            existing = session.query(PlanCatalog).first()
            if not existing:
                plans = [
                    PlanCatalog(slug="free", name="Free", price_pkr=Decimal("0.00"), price_usd=Decimal("0.00"), credits_monthly=10),
                    PlanCatalog(slug="starter", name="Starter", price_pkr=Decimal("1499.00"), price_usd=Decimal("7.00"), credits_monthly=80),
                    PlanCatalog(slug="pro", name="Pro", price_pkr=Decimal("4499.00"), price_usd=Decimal("19.00"), credits_monthly=300),
                    PlanCatalog(slug="architect", name="Architect", price_pkr=Decimal("11999.00"), price_usd=Decimal("49.00"), credits_monthly=1000),
                    PlanCatalog(slug="studio", name="Studio", price_pkr=Decimal("29999.00"), price_usd=Decimal("129.00"), credits_monthly=3000),
                ]
                for p in plans:
                    session.add(p)
                session.commit()
    except Exception:
        pass


try:
    user_models.Base.metadata.create_all(bind=engine)
    project_models.Base.metadata.create_all(bind=engine)
    monetization_models.Base.metadata.create_all(bind=engine)
    _ensure_transaction_columns()
    _ensure_user_columns()
    _ensure_plan_catalog()
except Exception:
    logger.exception("Database initialization failed")
_check_production_secrets()

app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(payments.router, prefix=settings.API_V1_STR)
app.include_router(plans.router, prefix=settings.API_V1_STR)
app.include_router(projects.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)
app.include_router(collaboration.router)


@app.get("/")
def root():
    return {
        "message": "NakshaAI Core API is running",
        "docs_url": "/docs",
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
    }


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db_status = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
    ops.record_health(db_status == "ok")
    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "database": db_status,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
