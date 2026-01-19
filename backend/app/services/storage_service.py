"""Storage service for file operations with MinIO/S3."""

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from app.config import settings
from app.core.exceptions import StorageError
from app.core.logging import get_logger

logger = get_logger(__name__)


class StorageService:
    """Service for file storage operations using S3/MinIO."""

    def __init__(self) -> None:
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name=settings.s3_region,
            config=Config(signature_version="s3v4"),
        )
        self.bucket = settings.s3_bucket

    async def upload_file(
        self,
        file_path: str,
        content: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        """Upload a file to storage."""
        try:
            self.client.put_object(
                Bucket=self.bucket,
                Key=file_path,
                Body=content,
                ContentType=content_type,
            )
            logger.info("file_uploaded", path=file_path, size=len(content))
            return file_path
        except ClientError as e:
            logger.error("upload_failed", path=file_path, error=str(e))
            raise StorageError(f"Failed to upload file: {e}") from e

    async def download_file(self, file_path: str) -> bytes:
        """Download a file from storage."""
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=file_path)
            return response["Body"].read()
        except ClientError as e:
            logger.error("download_failed", path=file_path, error=str(e))
            raise StorageError(f"Failed to download file: {e}") from e

    async def delete_file(self, file_path: str) -> None:
        """Delete a file from storage."""
        try:
            self.client.delete_object(Bucket=self.bucket, Key=file_path)
            logger.info("file_deleted", path=file_path)
        except ClientError as e:
            logger.error("delete_failed", path=file_path, error=str(e))
            raise StorageError(f"Failed to delete file: {e}") from e

    async def get_presigned_url(
        self,
        file_path: str,
        expires_in: int = 300,
    ) -> str:
        """Generate a presigned URL for file download."""
        try:
            url = self.client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket, "Key": file_path},
                ExpiresIn=expires_in,
            )
            return url
        except ClientError as e:
            logger.error("presigned_url_failed", path=file_path, error=str(e))
            raise StorageError(f"Failed to generate presigned URL: {e}") from e

    async def file_exists(self, file_path: str) -> bool:
        """Check if a file exists in storage."""
        try:
            self.client.head_object(Bucket=self.bucket, Key=file_path)
            return True
        except ClientError:
            return False

    async def health_check(self) -> bool:
        """Check if storage is accessible."""
        try:
            self.client.head_bucket(Bucket=self.bucket)
            return True
        except ClientError as e:
            logger.error("storage_health_check_failed", error=str(e))
            return False


# Global instance
storage_service = StorageService()
