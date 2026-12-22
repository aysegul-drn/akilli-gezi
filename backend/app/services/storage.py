"""MinIO / S3 uyumlu nesne depolama servisi.

Kurallar:
- Bucket her zaman private oluşturulur; herkese açık okuma politikası verilmez.
- Ses dosyalarına yalnızca süreli imzalı URL (presigned URL) ile erişilir.
- boto3 çağrıları `asyncio.to_thread` ile yürütülür; event loop bloklanmaz.
"""

from __future__ import annotations

import asyncio
from typing import Any, Protocol

from app.core.config import Settings
from app.services.errors import StorageError


class AudioStorage(Protocol):
    """Ses dosyalarını depolayan ve imzalı URL üreten soyut arayüz."""

    async def ensure_bucket(self) -> None: ...

    async def upload_audio(
        self, key: str, data: bytes, content_type: str = "audio/mpeg"
    ) -> str: ...

    async def generate_presigned_url(
        self, key: str, expires_in: int | None = None
    ) -> str: ...


class S3AudioStorage:
    """MinIO ve AWS S3 uyumlu depolama uygulaması (boto3)."""

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self._bucket = settings.s3_bucket
        self._presigned_expire = settings.s3_presigned_expire_seconds
        if client is not None:
            self._client = client
        else:
            import boto3  # type: ignore[import-untyped]
            from botocore.config import Config  # type: ignore[import-untyped]

            self._client = boto3.client(
                "s3",
                endpoint_url=settings.s3_endpoint_url,
                aws_access_key_id=settings.s3_access_key.get_secret_value(),
                aws_secret_access_key=settings.s3_secret_key.get_secret_value(),
                region_name=settings.s3_region,
                config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
            )

    def _ensure_bucket_sync(self) -> None:
        try:
            self._client.head_bucket(Bucket=self._bucket)
        except Exception:
            # Bucket yoksa private olarak oluştur (ACL varsayılanı private).
            self._client.create_bucket(Bucket=self._bucket)

    async def ensure_bucket(self) -> None:
        try:
            await asyncio.to_thread(self._ensure_bucket_sync)
        except Exception as exc:
            raise StorageError from exc

    async def upload_audio(
        self, key: str, data: bytes, content_type: str = "audio/mpeg"
    ) -> str:
        try:
            await self.ensure_bucket()
            await asyncio.to_thread(
                self._client.put_object,
                Bucket=self._bucket,
                Key=key,
                Body=data,
                ContentType=content_type,
                CacheControl="private, max-age=31536000, immutable",
            )
            return key
        except StorageError:
            raise
        except Exception as exc:
            raise StorageError from exc

    async def generate_presigned_url(
        self, key: str, expires_in: int | None = None
    ) -> str:
        ttl = expires_in if expires_in is not None else self._presigned_expire
        try:
            url: str = await asyncio.to_thread(
                self._client.generate_presigned_url,
                "get_object",
                Params={"Bucket": self._bucket, "Key": key},
                ExpiresIn=ttl,
            )
            return url
        except Exception as exc:
            raise StorageError from exc
