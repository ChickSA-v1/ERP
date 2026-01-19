"""Document upload and management endpoints."""

import hashlib
import uuid
from typing import Annotated

from fastapi import APIRouter, File, Query, UploadFile
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import ClientIP, CurrentUser, DBSession
from app.core.exceptions import DocumentNotFoundError, FileSizeError, FileTypeError
from app.core.logging import get_logger
from app.models.audit_log import AuditLog
from app.models.document import Document, DocumentStatus, DocumentType

logger = get_logger(__name__)

router = APIRouter()

# Allowed file types and max size
ALLOWED_TYPES = {
    "application/pdf": DocumentType.PDF,
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": DocumentType.EXCEL,
    "application/vnd.ms-excel": DocumentType.EXCEL,
    "image/jpeg": DocumentType.IMAGE,
    "image/png": DocumentType.IMAGE,
    "image/webp": DocumentType.IMAGE,
}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


class DocumentResponse(BaseModel):
    """Document response schema."""

    id: str
    filename: str
    original_filename: str
    mime_type: str
    file_size: int
    status: str
    document_type: str
    created_at: str
    uploaded_by: str


class DocumentListResponse(BaseModel):
    """Document list response."""

    success: bool = True
    data: list[DocumentResponse]
    meta: dict


@router.post("/upload")
async def upload_document(
    file: Annotated[UploadFile, File(description="Document to upload")],
    db: DBSession,
    current_user: CurrentUser,
    client_ip: ClientIP,
) -> dict:
    """Upload a document for processing."""
    # Validate file type
    if file.content_type not in ALLOWED_TYPES:
        raise FileTypeError(list(ALLOWED_TYPES.keys()))

    # Read file content
    content = await file.read()
    file_size = len(content)

    # Validate file size
    if file_size > MAX_FILE_SIZE:
        raise FileSizeError(MAX_FILE_SIZE // (1024 * 1024))

    # Calculate file hash for duplicate detection
    file_hash = hashlib.sha256(content).hexdigest()

    # Generate unique filename
    file_ext = file.filename.split(".")[-1] if "." in file.filename else ""
    unique_filename = f"{uuid.uuid4()}.{file_ext}"
    storage_path = f"documents/{unique_filename}"

    # Store file in MinIO (import here to avoid circular imports)
    from app.services.storage_service import storage_service

    await storage_service.upload_file(
        file_path=storage_path,
        content=content,
        content_type=file.content_type,
    )

    # Create document record
    document = Document(
        filename=unique_filename,
        original_filename=file.filename,
        mime_type=file.content_type,
        file_size=file_size,
        storage_path=storage_path,
        file_hash=file_hash,
        document_type=ALLOWED_TYPES[file.content_type],
        status=DocumentStatus.UPLOADED,
        uploaded_by=current_user.id,
    )
    db.add(document)

    # Create audit log
    audit_log = AuditLog.log_create(
        user_id=current_user.id,
        resource_type="document",
        resource_id=str(document.id),
        data={"filename": file.filename, "size": file_size},
        ip_address=client_ip,
    )
    db.add(audit_log)

    await db.commit()
    await db.refresh(document)

    # Queue extraction task
    from app.workers.tasks.extraction_task import process_document

    process_document.delay(str(document.id))

    logger.info(
        "document_uploaded",
        document_id=str(document.id),
        filename=file.filename,
        size=file_size,
        user_id=str(current_user.id),
    )

    return {
        "success": True,
        "data": {
            "id": str(document.id),
            "filename": document.original_filename,
            "status": document.status.value,
        },
        "message": "Document uploaded and queued for processing",
    }


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    db: DBSession,
    current_user: CurrentUser,
    status: Annotated[str | None, Query(description="Filter by status")] = None,
    skip: int = 0,
    limit: int = 20,
) -> DocumentListResponse:
    """List uploaded documents."""
    query = select(Document).where(Document.deleted_at.is_(None))

    if status:
        query = query.where(Document.status == DocumentStatus(status))

    query = query.order_by(Document.created_at.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    documents = result.scalars().all()

    # Count total
    count_query = select(Document).where(Document.deleted_at.is_(None))
    if status:
        count_query = count_query.where(Document.status == DocumentStatus(status))
    count_result = await db.execute(count_query)
    total = len(count_result.scalars().all())

    return DocumentListResponse(
        data=[
            DocumentResponse(
                id=str(d.id),
                filename=d.filename,
                original_filename=d.original_filename,
                mime_type=d.mime_type,
                file_size=d.file_size,
                status=d.status.value,
                document_type=d.document_type.value,
                created_at=d.created_at.isoformat(),
                uploaded_by=str(d.uploaded_by),
            )
            for d in documents
        ],
        meta={"skip": skip, "limit": limit, "total": total},
    )


@router.get("/{document_id}")
async def get_document(
    document_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
) -> dict:
    """Get document details."""
    result = await db.execute(
        select(Document).where(
            Document.id == document_id, Document.deleted_at.is_(None)
        )
    )
    document = result.scalar_one_or_none()

    if not document:
        raise DocumentNotFoundError(str(document_id))

    return {
        "success": True,
        "data": {
            "id": str(document.id),
            "filename": document.filename,
            "original_filename": document.original_filename,
            "mime_type": document.mime_type,
            "file_size": document.file_size,
            "file_size_mb": document.file_size_mb,
            "status": document.status.value,
            "document_type": document.document_type.value,
            "error_message": document.error_message,
            "created_at": document.created_at.isoformat(),
        },
    }


@router.get("/{document_id}/download")
async def get_download_url(
    document_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
) -> dict:
    """Get presigned download URL for document."""
    result = await db.execute(
        select(Document).where(
            Document.id == document_id, Document.deleted_at.is_(None)
        )
    )
    document = result.scalar_one_or_none()

    if not document:
        raise DocumentNotFoundError(str(document_id))

    from app.services.storage_service import storage_service

    url = await storage_service.get_presigned_url(
        document.storage_path,
        expires_in=300,  # 5 minutes
    )

    return {
        "success": True,
        "data": {
            "url": url,
            "filename": document.original_filename,
            "expires_in": 300,
        },
    }


@router.delete("/{document_id}")
async def delete_document(
    document_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
    client_ip: ClientIP,
) -> dict:
    """Soft delete a document."""
    from datetime import datetime, timezone

    result = await db.execute(
        select(Document).where(
            Document.id == document_id, Document.deleted_at.is_(None)
        )
    )
    document = result.scalar_one_or_none()

    if not document:
        raise DocumentNotFoundError(str(document_id))

    # Soft delete
    document.deleted_at = datetime.now(timezone.utc)

    # Audit log
    audit_log = AuditLog.log_delete(
        user_id=current_user.id,
        resource_type="document",
        resource_id=str(document_id),
        ip_address=client_ip,
    )
    db.add(audit_log)

    await db.commit()

    return {"success": True, "message": "Document deleted"}
