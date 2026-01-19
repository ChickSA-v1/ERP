"""Document extraction Celery task."""

import asyncio
from uuid import UUID

from celery import shared_task
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.logging import get_logger, log_task
from app.db.session import async_session_maker
from app.models.document import Document, DocumentStatus, DocumentType
from app.models.extraction import Extraction, ExtractionStatus

logger = get_logger(__name__)


async def _process_document_async(document_id: str) -> dict:
    """Process document extraction asynchronously."""
    async with async_session_maker() as db:
        # Get document
        result = await db.execute(
            select(Document).where(Document.id == UUID(document_id))
        )
        document = result.scalar_one_or_none()

        if not document:
            raise ValueError(f"Document {document_id} not found")

        # Update status to processing
        document.status = DocumentStatus.PROCESSING
        await db.commit()

        try:
            # Download file from storage
            from app.services.storage_service import storage_service

            file_content = await storage_service.download_file(document.storage_path)

            # Extract text based on document type
            extracted_text = ""
            if document.document_type == DocumentType.PDF:
                extracted_text = await _extract_from_pdf(file_content)
            elif document.document_type == DocumentType.EXCEL:
                extracted_text = await _extract_from_excel(file_content)
            elif document.document_type == DocumentType.IMAGE:
                extracted_text = await _extract_from_image(file_content)

            # Run LLM extraction
            extraction_result = await _run_llm_extraction(extracted_text)

            # Check for duplicates
            is_duplicate, duplicate_of = await _check_duplicates(
                db, extraction_result, document_id
            )

            # Calculate confidence
            overall_confidence = _calculate_confidence(extraction_result)
            needs_review = (
                overall_confidence < settings.extraction_confidence_threshold
                or is_duplicate
            )

            # Create extraction record
            extraction = Extraction(
                document_id=document.id,
                model_version=_get_model_version(),
                status=ExtractionStatus.NEEDS_REVIEW
                if needs_review
                else ExtractionStatus.APPROVED,
                raw_extracted_json=extraction_result.get("raw", {}),
                confidence_scores=extraction_result.get("confidence", {}),
                overall_confidence=overall_confidence,
                vendor_name=extraction_result.get("vendor"),
                amount=extraction_result.get("amount"),
                currency=extraction_result.get("currency", "SAR"),
                expense_date=extraction_result.get("date"),
                vat_amount=extraction_result.get("vat_amount"),
                vat_rate=extraction_result.get("vat_rate"),
                category_guess=extraction_result.get("category"),
                payment_method=extraction_result.get("payment_method"),
                invoice_number=extraction_result.get("invoice_number"),
                description=extraction_result.get("description"),
                ocr_text=extracted_text[:5000],  # Store first 5000 chars
                is_potential_duplicate=is_duplicate,
                duplicate_of_id=duplicate_of,
            )
            db.add(extraction)

            # Update document status
            document.status = DocumentStatus.EXTRACTED
            await db.commit()

            logger.info(
                "extraction_completed",
                document_id=document_id,
                confidence=overall_confidence,
                needs_review=needs_review,
            )

            return {
                "status": "success",
                "extraction_id": str(extraction.id),
                "confidence": overall_confidence,
                "needs_review": needs_review,
            }

        except Exception as e:
            logger.error(
                "extraction_failed",
                document_id=document_id,
                error=str(e),
                exc_info=True,
            )

            # Update document status to failed
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)[:500]
            await db.commit()

            raise


async def _extract_from_pdf(content: bytes) -> str:
    """Extract text from PDF using PyPDF2, fallback to OCR."""
    import io

    from PyPDF2 import PdfReader

    text = ""

    try:
        reader = PdfReader(io.BytesIO(content))
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    except Exception as e:
        logger.warning("pdf_text_extraction_failed", error=str(e))

    # If no text extracted, fall back to OCR
    if not text.strip():
        text = await _ocr_pdf(content)

    return text


async def _ocr_pdf(content: bytes) -> str:
    """OCR a PDF document."""
    import io
    import tempfile

    import pytesseract
    from pdf2image import convert_from_bytes
    from PIL import Image

    text = ""

    try:
        # Convert PDF to images
        images = convert_from_bytes(content, dpi=200)

        for i, image in enumerate(images[:10]):  # Limit to 10 pages
            page_text = pytesseract.image_to_string(image, lang="eng+ara")
            text += page_text + "\n"

    except Exception as e:
        logger.error("ocr_failed", error=str(e))

    return text


async def _extract_from_image(content: bytes) -> str:
    """Extract text from image using OCR."""
    import io

    import pytesseract
    from PIL import Image

    try:
        image = Image.open(io.BytesIO(content))
        text = pytesseract.image_to_string(image, lang="eng+ara")
        return text
    except Exception as e:
        logger.error("image_ocr_failed", error=str(e))
        return ""


async def _extract_from_excel(content: bytes) -> str:
    """Extract text/data from Excel file."""
    import io

    import pandas as pd

    try:
        # Read Excel file
        df = pd.read_excel(io.BytesIO(content))

        # Convert to text representation
        text = df.to_string()

        # Also capture column headers
        headers = ", ".join(str(col) for col in df.columns)
        text = f"Columns: {headers}\n\n{text}"

        return text
    except Exception as e:
        logger.error("excel_extraction_failed", error=str(e))
        return ""


async def _run_llm_extraction(text: str) -> dict:
    """Run LLM extraction using configured provider."""
    if settings.llm_provider == "ollama":
        return await _extract_with_ollama(text)
    elif settings.llm_provider == "openai":
        return await _extract_with_openai(text)
    elif settings.llm_provider == "anthropic":
        return await _extract_with_anthropic(text)
    else:
        raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")


async def _extract_with_ollama(text: str) -> dict:
    """Extract using local Ollama."""
    import httpx

    prompt = _get_extraction_prompt(text)

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.ollama_host}/api/generate",
            json={
                "model": settings.ollama_model,
                "prompt": prompt,
                "stream": False,
                "format": "json",
            },
        )
        response.raise_for_status()
        result = response.json()

    return _parse_llm_response(result.get("response", "{}"))


async def _extract_with_openai(text: str) -> dict:
    """Extract using OpenAI API."""
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=settings.openai_api_key)

    prompt = _get_extraction_prompt(text)

    response = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {
                "role": "system",
                "content": "You are a document extraction assistant. Extract structured data from documents and return valid JSON.",
            },
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )

    return _parse_llm_response(response.choices[0].message.content)


async def _extract_with_anthropic(text: str) -> dict:
    """Extract using Anthropic Claude API."""
    from anthropic import AsyncAnthropic

    client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    prompt = _get_extraction_prompt(text)

    response = await client.messages.create(
        model=settings.anthropic_model,
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    return _parse_llm_response(response.content[0].text)


def _get_extraction_prompt(text: str) -> str:
    """Generate extraction prompt for LLM."""
    # Truncate text if too long
    max_text_length = 4000
    if len(text) > max_text_length:
        text = text[:max_text_length] + "..."

    return f"""Extract the following information from this document and return as JSON:

- vendor: The vendor/merchant name
- amount: The total amount (number only)
- currency: Currency code (default SAR)
- date: Date in YYYY-MM-DD format
- vat_amount: VAT/tax amount if present (number only)
- vat_rate: VAT rate percentage if present (number only)
- category: Suggested expense category (e.g., Office Supplies, Travel, IT, Marketing)
- payment_method: Payment method if mentioned (e.g., Cash, Credit Card, Bank Transfer)
- invoice_number: Invoice or receipt number if present
- description: Brief description of the expense

For each field, also provide a confidence score (0-1) in a separate "confidence" object.

Document text:
---
{text}
---

Return valid JSON with the extracted fields and confidence scores. If a field cannot be determined, use null."""


def _parse_llm_response(response_text: str) -> dict:
    """Parse LLM response and extract fields."""
    import json

    try:
        # Try to parse as JSON
        data = json.loads(response_text)

        # Ensure expected structure
        result = {
            "vendor": data.get("vendor"),
            "amount": _parse_amount(data.get("amount")),
            "currency": data.get("currency", "SAR"),
            "date": data.get("date"),
            "vat_amount": _parse_amount(data.get("vat_amount")),
            "vat_rate": _parse_amount(data.get("vat_rate")),
            "category": data.get("category"),
            "payment_method": data.get("payment_method"),
            "invoice_number": data.get("invoice_number"),
            "description": data.get("description"),
            "confidence": data.get("confidence", {}),
            "raw": data,
        }

        return result

    except json.JSONDecodeError:
        logger.warning("llm_response_not_json", response=response_text[:200])
        return {"raw": {"text": response_text}}


def _parse_amount(value) -> float | None:
    """Parse amount from various formats."""
    if value is None:
        return None

    if isinstance(value, (int, float)):
        return float(value)

    if isinstance(value, str):
        # Remove currency symbols and commas
        cleaned = value.replace(",", "").replace("SAR", "").replace("$", "").strip()
        try:
            return float(cleaned)
        except ValueError:
            return None

    return None


def _calculate_confidence(extraction_result: dict) -> float:
    """Calculate overall confidence score."""
    confidence_scores = extraction_result.get("confidence", {})

    if not confidence_scores:
        # If no confidence scores, estimate based on presence of fields
        fields = ["vendor", "amount", "date"]
        present = sum(1 for f in fields if extraction_result.get(f))
        return present / len(fields)

    # Average of all confidence scores
    scores = [v for v in confidence_scores.values() if isinstance(v, (int, float))]
    if scores:
        return sum(scores) / len(scores)

    return 0.5


async def _check_duplicates(
    db: AsyncSession, extraction_result: dict, document_id: str
) -> tuple[bool, UUID | None]:
    """Check for potential duplicate expenses."""
    from datetime import datetime, timedelta

    vendor = extraction_result.get("vendor")
    amount = extraction_result.get("amount")
    date_str = extraction_result.get("date")

    if not (vendor and amount and date_str):
        return False, None

    try:
        expense_date = datetime.fromisoformat(date_str).date()
    except ValueError:
        return False, None

    # Look for existing extraction with same vendor/amount within 3 days
    date_start = expense_date - timedelta(days=3)
    date_end = expense_date + timedelta(days=3)

    from app.models.vendor import Vendor

    normalized_vendor = Vendor.normalize_name(vendor)

    result = await db.execute(
        select(Extraction)
        .where(
            Extraction.document_id != UUID(document_id),
            Extraction.amount == amount,
            Extraction.status.in_(
                [ExtractionStatus.APPROVED, ExtractionStatus.NEEDS_REVIEW]
            ),
        )
        .limit(5)
    )
    existing = result.scalars().all()

    for ext in existing:
        if ext.vendor_name:
            existing_normalized = Vendor.normalize_name(ext.vendor_name)
            # Simple fuzzy match - vendor names contain each other
            if (
                normalized_vendor in existing_normalized
                or existing_normalized in normalized_vendor
            ):
                return True, ext.id

    return False, None


def _get_model_version() -> str:
    """Get current model version string."""
    if settings.llm_provider == "ollama":
        return f"ollama/{settings.ollama_model}"
    elif settings.llm_provider == "openai":
        return f"openai/{settings.openai_model}"
    elif settings.llm_provider == "anthropic":
        return f"anthropic/{settings.anthropic_model}"
    return "unknown"


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def process_document(self, document_id: str) -> dict:
    """Celery task to process a document."""
    task_id = self.request.id
    log_task("process_document", task_id, "started", document_id=document_id)

    try:
        # Run async function in event loop
        result = asyncio.get_event_loop().run_until_complete(
            _process_document_async(document_id)
        )
        log_task("process_document", task_id, "completed", document_id=document_id)
        return result
    except Exception as e:
        log_task(
            "process_document",
            task_id,
            "failed",
            document_id=document_id,
            error=str(e),
        )
        raise
