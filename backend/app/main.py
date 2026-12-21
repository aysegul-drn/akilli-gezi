from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.api.cookies import CSRF_HEADER_NAME
from app.api.errors import register_exception_handlers
from app.api.v1.auth import router as auth_router
from app.core.cache import create_redis
from app.core.config import get_settings
from app.db.session import create_engine, create_session_factory


class HealthResponse(BaseModel):
    status: str
    app: str
    environment: str


def create_app() -> FastAPI:
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        # Motor ve Redis istemcisi uygulama yaşam döngüsüne bağlıdır; ilk kullanıma kadar
        # gerçek bağlantı açılmaz.
        engine = create_engine(settings)
        application.state.engine = engine
        application.state.session_factory = create_session_factory(engine)
        redis = create_redis(settings)
        application.state.redis = redis
        try:
            yield
        finally:
            await redis.aclose()
            await engine.dispose()

    application = FastAPI(
        title=settings.app_name,
        lifespan=lifespan,
        # Üretimde dokümantasyon uçları kapatılır (bilgi sızıntısını önler).
        docs_url=None if settings.app_env == "production" else "/docs",
        redoc_url=None,
        openapi_url=None if settings.app_env == "production" else "/openapi.json",
    )

    # Çerezli istekler için yalnızca açıkça listelenen frontend kaynaklarına izin verilir.
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", CSRF_HEADER_NAME],
        max_age=600,
    )

    register_exception_handlers(application)
    application.include_router(auth_router)

    @application.get("/health", response_model=HealthResponse, tags=["sistem"])
    async def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            app=settings.app_name,
            environment=settings.app_env,
        )

    return application


app = create_app()
