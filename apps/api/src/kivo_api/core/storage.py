"""Private S3-compatible object storage client (MinIO locally, R2/S3 in prod).

Enforces:
- Opaque server-generated object keys (never trusts user filenames).
- Short-lived single-object signed PUT/GET URLs (default 5 min TTL).
- Never logs signed URLs or credentials.
- Clean interface so tests can inject an in-memory fake storage adapter.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID, uuid4

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from kivo_api.core.config import settings


@dataclass(frozen=True)
class ObjectMetadata:
    size_bytes: int
    content_type: str | None
    etag: str | None


class ObjectStorage(Protocol):
    def generate_upload_url(
        self, *, object_key: str, content_type: str, expires_in: int | None = None
    ) -> str: ...

    def generate_download_url(
        self,
        *,
        object_key: str,
        filename: str | None = None,
        expires_in: int | None = None,
    ) -> str: ...

    def head_object(self, *, object_key: str) -> ObjectMetadata | None: ...

    def get_object_bytes(self, *, object_key: str) -> bytes: ...

    def put_object_bytes(
        self, *, object_key: str, data: bytes, content_type: str
    ) -> str: ...

    def delete_object(self, *, object_key: str) -> None: ...


def build_opaque_source_key(
    *, workspace_id: UUID, source_id: UUID, version_number: int, ext: str
) -> str:
    safe_ext = ext.lower().lstrip(".")
    nonce = uuid4().hex
    return f"workspaces/{workspace_id}/sources/{source_id}/v{version_number}/{nonce}.{safe_ext}"


def build_opaque_export_key(*, workspace_id: UUID, export_id: UUID, ext: str) -> str:
    safe_ext = ext.lower().lstrip(".")
    nonce = uuid4().hex
    return f"workspaces/{workspace_id}/exports/{export_id}/{nonce}.{safe_ext}"


class S3ObjectStorage:
    def __init__(self) -> None:
        addressing = "path" if settings.storage_force_path_style else "virtual"
        self._bucket = settings.storage_bucket
        self._client = boto3.client(
            "s3",
            endpoint_url=settings.storage_endpoint_url or None,
            region_name=settings.storage_region,
            aws_access_key_id=settings.storage_access_key_id,
            aws_secret_access_key=settings.storage_secret_access_key,
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": addressing},
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
        )

    def generate_upload_url(
        self, *, object_key: str, content_type: str, expires_in: int | None = None
    ) -> str:
        ttl = expires_in or settings.signed_upload_ttl_seconds
        return self._client.generate_presigned_url(
            ClientMethod="put_object",
            Params={
                "Bucket": self._bucket,
                "Key": object_key,
                "ContentType": content_type,
            },
            ExpiresIn=ttl,
        )

    def generate_download_url(
        self,
        *,
        object_key: str,
        filename: str | None = None,
        expires_in: int | None = None,
    ) -> str:
        ttl = expires_in or settings.signed_download_ttl_seconds
        params: dict[str, str] = {"Bucket": self._bucket, "Key": object_key}
        if filename:
            safe_name = filename.replace('"', "").replace("\r", "").replace("\n", "")
            params["ResponseContentDisposition"] = f'attachment; filename="{safe_name}"'
        return self._client.generate_presigned_url(
            ClientMethod="get_object",
            Params=params,
            ExpiresIn=ttl,
        )

    def head_object(self, *, object_key: str) -> ObjectMetadata | None:
        try:
            resp = self._client.head_object(Bucket=self._bucket, Key=object_key)
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code in {"404", "NoSuchKey", "NotFound"}:
                return None
            raise
        return ObjectMetadata(
            size_bytes=int(resp.get("ContentLength", 0)),
            content_type=resp.get("ContentType"),
            etag=str(resp.get("ETag", "")).strip('"') or None,
        )

    def get_object_bytes(self, *, object_key: str) -> bytes:
        resp = self._client.get_object(Bucket=self._bucket, Key=object_key)
        return resp["Body"].read()

    def put_object_bytes(
        self, *, object_key: str, data: bytes, content_type: str
    ) -> str:
        self._client.put_object(
            Bucket=self._bucket,
            Key=object_key,
            Body=data,
            ContentType=content_type,
        )
        return hashlib.sha256(data).hexdigest()

    def delete_object(self, *, object_key: str) -> None:
        self._client.delete_object(Bucket=self._bucket, Key=object_key)


_storage_instance: ObjectStorage | None = None


def get_storage() -> ObjectStorage:
    global _storage_instance
    if _storage_instance is None:
        _storage_instance = S3ObjectStorage()
    return _storage_instance


def set_storage_override(storage: ObjectStorage | None) -> None:
    """Allow dependency injection in automated tests."""
    global _storage_instance
    _storage_instance = storage
