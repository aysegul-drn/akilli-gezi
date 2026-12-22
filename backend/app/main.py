from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel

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
        # Motor ve bağlantı havuzu uygulama yaşam döngüsüne bağlıdır; ilk sorguya kadar
        # gerçek bağlantı açılmaz.
        engine = create_engine(settings)
        application.state.engine = engine
        application.state.session_factory = create_session_factory(engine)
        try:
            yield
        finally:
            await engine.dispose()

    application = FastAPI(
        title=settings.app_name,
        lifespan=lifespan,
        # Üretimde dokümantasyon uçları kapatılır (bilgi sızıntısını önler).
        docs_url=None if settings.app_env == "production" else "/docs",
        redoc_url=None,
        openapi_url=None if settings.app_env == "production" else "/openapi.json",
    )

    @application.get("/health", response_model=HealthResponse, tags=["sistem"])
    async def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            app=settings.app_name,
            environment=settings.app_env,
        )

    return application


app = create_app()
