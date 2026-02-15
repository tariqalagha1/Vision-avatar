"""
Storage abstraction layer — supports local filesystem and S3-compatible storage.
"""

import os
import uuid
import shutil
from pathlib import Path
from typing import BinaryIO

from loguru import logger

from app.core.config import settings


class StorageBackend:
    """Abstract storage interface."""

    async def upload(self, file: BinaryIO, filename: str, folder: str = "") -> str:
        raise NotImplementedError

    async def upload_file(self, local_path: str, filename: str, folder: str = "") -> str:
        raise NotImplementedError

    async def download(self, path: str) -> bytes:
        raise NotImplementedError

    async def delete(self, path: str) -> bool:
        raise NotImplementedError

    def get_url(self, path: str) -> str:
        raise NotImplementedError


class LocalStorage(StorageBackend):
    """Local filesystem storage for development."""

    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    async def upload(self, file: BinaryIO, filename: str, folder: str = "") -> str:
        """Upload a file to local storage. Returns the relative path."""
        unique_name = f"{uuid.uuid4().hex}_{filename}"
        target_dir = self.base_path / folder
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / unique_name
        relative_path = str(target_path.relative_to(self.base_path))

        with open(target_path, "wb") as f:
            shutil.copyfileobj(file, f)

        logger.debug(f"File uploaded to local storage: {relative_path}")
        return relative_path

    async def upload_file(self, local_path: str, filename: str, folder: str = "") -> str:
        """Upload a file from local path to local storage. Returns the relative path."""
        with open(local_path, "rb") as f:
            return await self.upload(f, filename, folder)

    async def upload_bytes(self, data: bytes, filename: str, folder: str = "") -> str:
        """Upload bytes to local storage. Returns the relative path."""
        unique_name = f"{uuid.uuid4().hex}_{filename}"
        target_dir = self.base_path / folder
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / unique_name
        relative_path = str(target_path.relative_to(self.base_path))

        with open(target_path, "wb") as f:
            f.write(data)

        logger.debug(f"Bytes uploaded to local storage: {relative_path}")
        return relative_path

    async def download(self, path: str) -> bytes:
        """Download a file from local storage."""
        full_path = self.base_path / path
        with open(full_path, "rb") as f:
            return f.read()

    async def delete(self, path: str) -> bool:
        """Delete a file from local storage."""
        full_path = self.base_path / path
        if full_path.exists():
            full_path.unlink()
            logger.debug(f"File deleted from local storage: {path}")
            return True
        return False

    def get_url(self, path: str) -> str:
        """Get the HTTP URL for accessing the file via the web server."""
        # Return HTTP URL that maps to the mounted static files
        return f"/storage/{path}"

    def get_absolute_path(self, path: str) -> str:
        """Get the absolute filesystem path for a stored file."""
        return str((self.base_path / path).resolve())


class S3Storage(StorageBackend):
    """S3-compatible object storage (AWS S3, MinIO, etc.)."""

    def __init__(self):
        import boto3
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT_URL,
            aws_access_key_id=settings.S3_ACCESS_KEY,
            aws_secret_access_key=settings.S3_SECRET_KEY,
            region_name=settings.S3_REGION,
        )
        self.bucket = settings.S3_BUCKET_NAME
        self._ensure_bucket()

    def _ensure_bucket(self):
        """Create the bucket if it doesn't exist."""
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except Exception:
            self.client.create_bucket(Bucket=self.bucket)
            logger.info(f"Created S3 bucket: {self.bucket}")

    async def upload(self, file: BinaryIO, filename: str, folder: str = "") -> str:
        """Upload a file to S3. Returns the object key."""
        unique_name = f"{uuid.uuid4().hex}_{filename}"
        key = f"{folder}/{unique_name}" if folder else unique_name
        self.client.upload_fileobj(file, self.bucket, key)
        logger.debug(f"File uploaded to S3: {key}")
        return key

    async def upload_file(self, local_path: str, filename: str, folder: str = "") -> str:
        """Upload a file from local path to S3. Returns the object key."""
        with open(local_path, "rb") as f:
            return await self.upload(f, filename, folder)

    async def upload_bytes(self, data: bytes, filename: str, folder: str = "") -> str:
        """Upload bytes to S3. Returns the object key."""
        unique_name = f"{uuid.uuid4().hex}_{filename}"
        key = f"{folder}/{unique_name}" if folder else unique_name
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data)
        logger.debug(f"Bytes uploaded to S3: {key}")
        return key

    async def download(self, path: str) -> bytes:
        """Download a file from S3."""
        response = self.client.get_object(Bucket=self.bucket, Key=path)
        return response["Body"].read()

    async def delete(self, path: str) -> bool:
        """Delete a file from S3."""
        self.client.delete_object(Bucket=self.bucket, Key=path)
        logger.debug(f"File deleted from S3: {path}")
        return True

    def get_url(self, path: str) -> str:
        """Generate a presigned URL for the object."""
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": path},
            ExpiresIn=3600,
        )


def get_storage() -> StorageBackend:
    """Factory function to get the configured storage backend."""
    mode = os.environ.get("STORAGE_MODE", settings.STORAGE_TYPE).lower()
    if mode == "s3" or settings.STORAGE_TYPE == "s3":
        return S3Storage()
    return LocalStorage(settings.STORAGE_LOCAL_PATH)


# Singleton storage instance
storage = get_storage()
