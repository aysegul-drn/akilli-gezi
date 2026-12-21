"""Tek biçimli hata yanıtları: `{"error": {"code": ..., "fields"?: {...}}}`.

Kurallar:
- İç ayrıntı (stack, SQL, Redis hatası metni) istemciye gönderilmez.
- Doğrulama hatalarında girdinin kendisi (özellikle şifre) yankılanmaz.
"""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError

from app.services.errors import AppError


def _error_body(code: str, fields: dict[str, str] | None = None) -> dict[str, Any]:
    error: dict[str, Any] = {"code": code}
    if fields is not None:
        error["fields"] = fields
    return {"error": error}


async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=_error_body(exc.code))


async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    # Yalnızca alan adı ve hata türü döner; `input` alanı (girilen şifre dahil) bilerek atlanır.
    fields: dict[str, str] = {}
    for error in exc.errors():
        location = error.get("loc", ())
        field = str(location[-1]) if location else "body"
        fields.setdefault(field, str(error.get("type", "invalid")))
    return JSONResponse(
        status_code=422,
        content=_error_body("validation_error", fields),
    )


async def redis_error_handler(_: Request, exc: RedisError) -> JSONResponse:
    # Rate limit deposu erişilemezse istek reddedilir (fail-closed); iç ayrıntı gizlenir.
    return JSONResponse(status_code=503, content=_error_body("service_unavailable"))


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(RedisError, redis_error_handler)
