import time
from pathlib import Path
from typing import Protocol
from urllib.parse import urlencode
from uuid import UUID

import boto3
from botocore.client import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import Settings, get_settings
from app.core.security import sign_local_storage_token


class StorageBackend(Protocol):
    """Protocol for object storage presigning and health checks."""

    def generate_presigned_put(self, object_key: str, content_type: str) -> str: ...

    def generate_presigned_get(self, object_key: str) -> str: ...

    def check_health(self) -> bool: ...


class S3StorageService:
    """S3 / MinIO compatible storage helper using boto3."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        config = Config(signature_version="s3v4", s3={"addressing_style": "path"})
        self._internal_client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name=settings.s3_region,
            config=config,
        )
        self._public_client = boto3.client(
            "s3",
            endpoint_url=settings.s3_public_endpoint_url,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name=settings.s3_region,
            config=config,
        )

    def generate_presigned_put(self, object_key: str, content_type: str) -> str:
        """Return a presigned PUT URL usable directly by browser/mobile clients."""
        return self._public_client.generate_presigned_url(
            ClientMethod="put_object",
            Params={
                "Bucket": self.settings.s3_bucket,
                "Key": object_key,
                "ContentType": content_type,
            },
            ExpiresIn=self.settings.s3_presign_ttl_seconds,
        )

    def generate_presigned_get(self, object_key: str) -> str:
        """Return a presigned GET URL for peer audio validation playback."""
        return self._public_client.generate_presigned_url(
            ClientMethod="get_object",
            Params={
                "Bucket": self.settings.s3_bucket,
                "Key": object_key,
            },
            ExpiresIn=self.settings.s3_presign_ttl_seconds,
        )

    def check_health(self) -> bool:
        """Verify bucket existence on the internal S3/MinIO endpoint."""
        try:
            self._internal_client.head_bucket(Bucket=self.settings.s3_bucket)
            return True
        except (BotoCoreError, ClientError):
            return False


class LocalDiskStorageService:
    """Local filesystem storage backend for non-Docker development and testing."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.root = Path(settings.local_storage_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def resolve_safe_path(self, object_key: str) -> Path:
        """Resolve object_key safely under self.root, blocking directory traversal."""
        cleaned = object_key.lstrip("/")
        candidate = (self.root / cleaned).resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise ValueError("Invalid storage object key")
        return candidate

    def generate_presigned_put(self, object_key: str, content_type: str) -> str:
        expires_at = int(time.time()) + self.settings.s3_presign_ttl_seconds
        sig = sign_local_storage_token(
            object_key=object_key, method="PUT", expires_at=expires_at, settings=self.settings
        )
        qs = urlencode({"expires": expires_at, "sig": sig, "ct": content_type})
        return f"{self.settings.public_api_base_url.rstrip('/')}/v1/storage/local/{object_key}?{qs}"

    def generate_presigned_get(self, object_key: str) -> str:
        expires_at = int(time.time()) + self.settings.s3_presign_ttl_seconds
        sig = sign_local_storage_token(
            object_key=object_key, method="GET", expires_at=expires_at, settings=self.settings
        )
        qs = urlencode({"expires": expires_at, "sig": sig})
        return f"{self.settings.public_api_base_url.rstrip('/')}/v1/storage/local/{object_key}?{qs}"

    def check_health(self) -> bool:
        return self.root.is_dir()


MIME_TO_EXT: dict[str, str] = {
    "audio/webm": "webm",
    "audio/webm;codecs=opus": "webm",
    "audio/ogg": "ogg",
    "audio/ogg;codecs=opus": "ogg",
    "audio/wav": "wav",
}


def build_clip_object_key(dialect: str, clip_id: UUID, content_type: str) -> str:
    """Build a canonical server-owned S3 object key for an audio clip."""
    ext = MIME_TO_EXT.get(content_type.lower(), "webm")
    return f"clips/{dialect}/{clip_id}.{ext}"


def get_storage() -> StorageBackend:
    """FastAPI dependency returning the configured S3/MinIO or local disk storage backend."""
    settings = get_settings()
    if settings.storage_backend == "local":
        return LocalDiskStorageService(settings)
    return S3StorageService(settings)
