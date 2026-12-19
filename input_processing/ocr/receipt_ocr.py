"""Receipt OCR pipeline using RapidOCR, OpenCV, and Pillow."""

from __future__ import annotations

import io
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

from input_processing.schemas import (
    OCRTextBlock,
    ReceiptLineItemOCR,
    ReceiptOCRResult,
)

SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff", ".tif"}
DEFAULT_CONFIDENCE_THRESHOLD = 0.70

_LINE_ITEM_RE = re.compile(
    r"^(?P<name>[A-Za-z\u0900-\u097F][A-Za-z\u0900-\u097F\s\-]{1,40}?)\s+"
    r"(?P<qty>\d+(?:\.\d+)?)\s*"
    r"(?P<unit>kg|g|gm|l|ltr|ml|pcs|pc|piece|pieces|packet|bag|box|bottle|dozen)?\s*"
    r"(?:@|x|\*)?\s*(?:₹|rs\.?|inr)?\s*(?P<price>\d+(?:\.\d{1,2})?)?"
    r"(?:\s+(?:₹|rs\.?|inr)?\s*(?P<total>\d+(?:\.\d{1,2})?))?$",
    re.IGNORECASE,
)

_ocr_engine: Any = None


def get_ocr_engine() -> Any:
    """Lazily initialize and cache the RapidOCR engine."""
    global _ocr_engine
    if _ocr_engine is None:
        from rapidocr import RapidOCR

        _ocr_engine = RapidOCR()
    return _ocr_engine


def _to_decimal(val: str | None) -> Decimal | None:
    if not val:
        return None
    try:
        return Decimal(val)
    except (InvalidOperation, ValueError):
        return None


def _load_image_array(image_input: str | Path | bytes) -> np.ndarray:
    if isinstance(image_input, (str, Path)):
        path = Path(image_input)
        if path.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
            raise ValueError(f"Unsupported image format: {path.suffix}")
        if not path.exists():
            raise FileNotFoundError(f"Image file not found: {path}")
        pil_img = Image.open(path).convert("RGB")
    elif isinstance(image_input, (bytes, bytearray)):
        pil_img = Image.open(io.BytesIO(image_input)).convert("RGB")
    else:
        raise TypeError("image_input must be a file path or bytes")

    return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)


def parse_receipt_lines(
    blocks: list[OCRTextBlock],
    confidence_threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
) -> list[ReceiptLineItemOCR]:
    """Parse OCR text blocks into candidate ReceiptLineItemOCR entries without math."""
    items: list[ReceiptLineItemOCR] = []
    for idx, block in enumerate(blocks):
        line = block.text.strip()
        if not line:
            continue
        match = _LINE_ITEM_RE.match(line)
        if not match:
            continue

        product_name = match.group("name").strip()
        qty = _to_decimal(match.group("qty"))
        unit = match.group("unit").lower() if match.group("unit") else None
        unit_price = _to_decimal(match.group("price"))
        line_total = _to_decimal(match.group("total"))

        uncertain_fields: list[str] = []
        if block.confidence < confidence_threshold:
            uncertain_fields.append("raw_line")
        if product_name is None:
            uncertain_fields.append("product_name")
        if qty is None:
            uncertain_fields.append("quantity")
        if unit_price is None:
            uncertain_fields.append("unit_price")

        items.append(
            ReceiptLineItemOCR(
                line_index=idx,
                raw_line=line,
                product_name=product_name,
                quantity=qty,
                unit=unit,
                unit_price=unit_price,
                line_total=line_total,
                confidence=block.confidence,
                uncertain_fields=uncertain_fields,
            )
        )
    return items


def run_receipt_ocr(
    image_input: str | Path | bytes,
    confidence_threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
    ocr_engine: Any | None = None,
) -> ReceiptOCRResult:
    """Run RapidOCR on a receipt image and return structured ReceiptOCRResult."""
    img_array = _load_image_array(image_input)
    engine = ocr_engine or get_ocr_engine()
    result = engine(img_array)

    blocks: list[OCRTextBlock] = []
    raw_lines: list[str] = []
    uncertain_fields: list[str] = []
    unreadable_regions: list[str] = []

    # RapidOCR returns either an object with .boxes/.txts/.scores or a tuple (results, elapse)
    entries: list[tuple[list[list[float]], str, float]] = []
    if hasattr(result, "txts") and result.txts is not None and len(result.txts) > 0:
        boxes = getattr(result, "boxes", None)
        scores = getattr(result, "scores", None)
        if boxes is None:
            boxes = [[] for _ in result.txts]
        if scores is None:
            scores = [0.0 for _ in result.txts]
        for box, txt, score in zip(boxes, result.txts, scores):
            bbox_list = box.tolist() if hasattr(box, "tolist") else list(box)
            entries.append((bbox_list, str(txt), float(score)))
    elif isinstance(result, tuple) and result[0] is not None and len(result[0]) > 0:
        for item in result[0]:
            if len(item) >= 3:
                bbox, txt, score = item[0], item[1], item[2]
                bbox_list = bbox.tolist() if hasattr(bbox, "tolist") else list(bbox)
                entries.append((bbox_list, str(txt), float(score)))

    for bbox_list, txt, score in entries:
        clamped_score = max(0.0, min(1.0, score))
        is_uncertain = clamped_score < confidence_threshold
        if is_uncertain:
            unreadable_regions.append(txt)
        blocks.append(
            OCRTextBlock(
                text=txt,
                confidence=clamped_score,
                bbox=bbox_list,
                is_uncertain=is_uncertain,
            )
        )
        raw_lines.append(txt)

    overall_confidence = (
        sum(b.confidence for b in blocks) / len(blocks) if blocks else 0.0
    )
    line_items = parse_receipt_lines(blocks, confidence_threshold=confidence_threshold)

    needs_clarification = False
    clarification_prompt: str | None = None
    if not blocks:
        needs_clarification = True
        uncertain_fields.append("raw_text")
        clarification_prompt = "No readable text detected on receipt. Please upload a clearer image."
    elif overall_confidence < confidence_threshold or unreadable_regions:
        needs_clarification = True
        uncertain_fields.append("ocr_confidence")
        clarification_prompt = (
            "Some receipt text has low OCR confidence. Please verify the extracted items."
        )

    return ReceiptOCRResult(
        raw_text="\n".join(raw_lines),
        overall_confidence=overall_confidence,
        blocks=blocks,
        line_items=line_items,
        uncertain_fields=uncertain_fields,
        unreadable_regions=unreadable_regions,
        needs_clarification=needs_clarification,
        clarification_prompt=clarification_prompt,
    )
