"""Structured data extraction, ID resolution, and backend mapping subpackage."""

from input_processing.extraction.backend_mapper import build_copilot_payload
from input_processing.extraction.extractor import extract_from_ocr_result, extract_from_text
from input_processing.extraction.id_resolver import (
    resolve_customer_name,
    resolve_extraction_ids,
    resolve_product_name,
)
from input_processing.extraction.intent_detector import detect_intent

__all__ = [
    "build_copilot_payload",
    "detect_intent",
    "extract_from_ocr_result",
    "extract_from_text",
    "resolve_customer_name",
    "resolve_extraction_ids",
    "resolve_product_name",
]
