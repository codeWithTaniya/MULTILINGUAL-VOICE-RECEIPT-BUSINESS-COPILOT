"""Unified input-processing pipeline for text, voice, and receipt OCR."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from input_processing.extraction.backend_mapper import build_copilot_payload
from input_processing.extraction.extractor import extract_from_ocr_result, extract_from_text
from input_processing.extraction.id_resolver import resolve_extraction_ids
from input_processing.ocr.receipt_ocr import run_receipt_ocr
from input_processing.schemas import (
    InputProcessingResult,
    ReceiptOCRResult,
    VoiceTranscriptionResult,
)
from input_processing.voice.transcriber import transcribe_audio_bytes


def process_text_input(
    text: str,
    db: Session | None = None,
) -> InputProcessingResult:
    """Process raw text through extraction, read-only ID resolution, and backend mapping."""
    extraction = extract_from_text(text, source_type="text")
    id_resolution = resolve_extraction_ids(extraction, db=db)
    payload, ready, questions = build_copilot_payload(extraction, id_resolution)

    return InputProcessingResult(
        source_type="text",
        extraction=extraction,
        id_resolution=id_resolution,
        ready_for_copilot=ready,
        copilot_payload=payload,
        needs_clarification=not ready or bool(questions),
        clarification_questions=questions,
    )


def process_voice_input(
    voice_result: VoiceTranscriptionResult,
    db: Session | None = None,
) -> InputProcessingResult:
    """Feed VoiceTranscriptionResult into structured extraction, ID resolution, and mapping."""
    extraction = extract_from_text(voice_result.original_transcript, source_type="voice")
    id_resolution = resolve_extraction_ids(extraction, db=db)
    payload, ready, questions = build_copilot_payload(extraction, id_resolution)

    if voice_result.needs_clarification:
        ready = False
        payload = None
        if voice_result.clarification_prompt and voice_result.clarification_prompt not in questions:
            questions.insert(0, voice_result.clarification_prompt)
        elif not questions:
            questions.insert(0, "Voice transcription confidence is low. Please repeat or confirm.")

    return InputProcessingResult(
        source_type="voice",
        voice_result=voice_result,
        extraction=extraction,
        id_resolution=id_resolution,
        ready_for_copilot=ready,
        copilot_payload=payload,
        needs_clarification=not ready or bool(questions),
        clarification_questions=questions,
    )


def process_audio_bytes(
    audio_bytes: bytes,
    filename: str = "audio.wav",
    db: Session | None = None,
    **transcribe_kwargs: Any,
) -> InputProcessingResult:
    """Transcribe audio bytes and process through the unified pipeline."""
    voice_result = transcribe_audio_bytes(audio_bytes, filename=filename, **transcribe_kwargs)
    return process_voice_input(voice_result, db=db)


def process_receipt_ocr_result(
    ocr_result: ReceiptOCRResult,
    db: Session | None = None,
) -> InputProcessingResult:
    """Feed a ReceiptOCRResult into structured extraction, ID resolution, and mapping."""
    extraction = extract_from_ocr_result(ocr_result)
    id_resolution = resolve_extraction_ids(extraction, db=db)
    payload, ready, questions = build_copilot_payload(extraction, id_resolution)

    required_fields_uncertain = any(
        field in item.uncertain_fields
        for item in ocr_result.line_items
        for field in ("product_name", "quantity")
    )

    if ocr_result.needs_clarification or required_fields_uncertain:
        ready = False
        payload = None

        if required_fields_uncertain:
            questions.insert(
                0,
                "Some product names or quantities are uncertain. Please verify the receipt."
            )

    return InputProcessingResult(
        source_type="receipt_ocr",
        ocr_result=ocr_result,
        extraction=extraction,
        id_resolution=id_resolution,
        ready_for_copilot=ready,
        copilot_payload=payload,
        needs_clarification=not ready or bool(questions),
        clarification_questions=questions,
    )


def process_receipt_input(
    image_input: str | Path | bytes,
    db: Session | None = None,
    ocr_engine: Any | None = None,
) -> InputProcessingResult:
    """Run RapidOCR on a receipt image and process through extraction and ID resolution."""
    ocr_result = run_receipt_ocr(image_input, ocr_engine=ocr_engine)
    return process_receipt_ocr_result(ocr_result, db=db)
