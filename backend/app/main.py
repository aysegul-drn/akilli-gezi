from fastapi import FastAPI
from pydantic import BaseModel

from app.core.config import get_settings


class HealthResponse(BaseModel):
    status: str
    app: str
    environment: str


def create_app() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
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
