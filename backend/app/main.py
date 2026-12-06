"""FastAPI application entrypoint for Trade Sentinel AI."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.ml.predictor import ModelPredictor
from app.services.analysis_service import AnalysisService
from app.services.auth_service import seed_bootstrap_users


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Load persisted AI model once and ensure bootstrap accounts exist."""
    settings = get_settings()
    predictor = ModelPredictor(Path(settings.model_artifacts_dir))
    app.state.analysis_service = AnalysisService(predictor=predictor)

    with SessionLocal() as db:
        try:
            seed_bootstrap_users(db)
        except Exception:
            # Allow test harnesses or pre-migration imports without crashing lifespan
            db.rollback()
    yield


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Cross-Origin-Resource-Policy", "same-site")
        response.headers.setdefault(
            "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
        )
        return response

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"},
        )

    @app.get("/health", tags=["health"])
    def health(request: Request) -> dict[str, object]:
        db_ok = False
        with SessionLocal() as db:
            try:
                db.execute(text("SELECT 1"))
                db_ok = True
            except Exception:
                db_ok = False

        service: AnalysisService | None = getattr(request.app.state, "analysis_service", None)
        model_loaded = service is not None
        model_version = service.predictor.model_version if service is not None else None
        return {
            "status": "ok" if (db_ok and model_loaded) else "degraded",
            "service": settings.app_name,
            "version": settings.app_version,
            "database": "ok" if db_ok else "error",
            "model_loaded": model_loaded,
            "model_version": model_version,
        }

    app.include_router(api_v1_router)
    return app


app = create_app()
