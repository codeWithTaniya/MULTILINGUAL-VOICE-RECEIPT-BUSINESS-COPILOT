"""Receipt image upload and OCR preview endpoint."""

from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database.connection import get_db
from input_processing.pipeline import process_receipt_input
from input_processing.schemas import InputProcessingResult
from input_processing.ocr.receipt_ocr import SUPPORTED_IMAGE_EXTENSIONS

router = APIRouter(prefix="/receipts", tags=["Receipts"])

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@router.post("/upload", response_model=InputProcessingResult)
async def upload_receipt(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    extension = Path(file.filename or "").suffix.lower()

    if extension not in SUPPORTED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported image format. Upload JPG, PNG, BMP, WEBP, or TIFF.",
        )

    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="Uploaded file must be an image.",
        )

    image_bytes = await file.read(MAX_FILE_SIZE + 1)

    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    if len(image_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image is too large. Maximum upload size is 10 MB.",
        )

    try:
        return process_receipt_input(image_bytes, db=db)
    except (OSError, ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Could not process receipt image: {exc}",
        ) from exc
