"""Pydantic v2 schemas for voice recognition, receipt OCR, structured extraction, and ID resolution."""

from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

BusinessIntent = Literal["SALE", "RESTOCK", "PAYMENT", "QUERY", "UNKNOWN"]
SourceType = Literal["voice", "receipt_ocr", "text"]
ResolutionStatus = Literal["matched", "ambiguous", "not_found", "skipped"]


def _strip_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class TranscriptSegment(BaseModel):
    """Single timed speech segment returned by ASR."""

    text: str
    start_sec: float = Field(ge=0.0)
    end_sec: float = Field(ge=0.0)
    language: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    avg_logprob: float | None = None
    no_speech_prob: float | None = Field(default=None, ge=0.0, le=1.0)
    is_uncertain: bool = False

    @model_validator(mode="after")
    def validate_time_bounds(self) -> "TranscriptSegment":
        if self.end_sec < self.start_sec:
            raise ValueError("end_sec must be greater than or equal to start_sec")
        return self


class VoiceTranscriptionResult(BaseModel):
    """Output of multilingual voice transcription with uncertainty checks."""

    original_transcript: str
    detected_languages: list[str] = Field(default_factory=list)
    is_code_switched: bool = False
    confidence: float = Field(ge=0.0, le=1.0)
    segments: list[TranscriptSegment] = Field(default_factory=list)
    uncertain_segments: list[TranscriptSegment] = Field(default_factory=list)
    duration_sec: float | None = Field(default=None, ge=0.0)
    needs_clarification: bool = False
    clarification_prompt: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("clarification_prompt")
    @classmethod
    def clean_clarification_prompt(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)


class OCRTextBlock(BaseModel):
    """Single detected text region from receipt OCR."""

    text: str
    confidence: float = Field(ge=0.0, le=1.0)
    bbox: list[list[float]] = Field(default_factory=list)
    is_uncertain: bool = False


class ReceiptLineItemOCR(BaseModel):
    """Candidate line item parsed from OCR blocks without performing calculations."""

    line_index: int = Field(ge=0)
    raw_line: str
    product_name: str | None = None
    quantity: Decimal | None = Field(default=None, gt=0)
    unit: str | None = None
    unit_price: Decimal | None = Field(default=None, ge=0)
    line_total: Decimal | None = Field(default=None, ge=0)
    confidence: float = Field(ge=0.0, le=1.0)
    uncertain_fields: list[str] = Field(default_factory=list)

    @field_validator("product_name", "unit")
    @classmethod
    def clean_optional_strings(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)


class ReceiptOCRResult(BaseModel):
    """Output of receipt image OCR with confidence scores and flagged fields."""

    raw_text: str
    overall_confidence: float = Field(ge=0.0, le=1.0)
    blocks: list[OCRTextBlock] = Field(default_factory=list)
    line_items: list[ReceiptLineItemOCR] = Field(default_factory=list)
    supplier_name: str | None = None
    receipt_date: str | None = None
    receipt_total: Decimal | None = Field(default=None, ge=0)
    uncertain_fields: list[str] = Field(default_factory=list)
    unreadable_regions: list[str] = Field(default_factory=list)
    needs_clarification: bool = False
    clarification_prompt: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("supplier_name", "receipt_date", "clarification_prompt")
    @classmethod
    def clean_optional_strings(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)


class ExtractedItem(BaseModel):
    """Single extracted product entry; all financial math remains in backend Python services."""

    product_name: str | None = None
    quantity: Decimal | None = Field(default=None, gt=0)
    unit: str | None = None
    unit_price: Decimal | None = Field(default=None, ge=0)
    unit_cost: Decimal | None = Field(default=None, ge=0)
    line_total: Decimal | None = Field(default=None, ge=0)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    uncertain_fields: list[str] = Field(default_factory=list)

    @field_validator("product_name", "unit")
    @classmethod
    def clean_optional_strings(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)


class ExtractedPayment(BaseModel):
    """Payment or credit (udhaar) metadata extracted from input."""

    amount: Decimal | None = Field(default=None, gt=0)
    payment_method: str | None = None
    is_credit: bool = False
    sale_id: int | None = Field(default=None, gt=0)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    uncertain_fields: list[str] = Field(default_factory=list)

    @field_validator("payment_method")
    @classmethod
    def normalize_payment_method(cls, value: str | None) -> str | None:
        cleaned = _strip_optional_text(value)
        return cleaned.lower() if cleaned else None


class StructuredExtractionResult(BaseModel):
    """Normalized structured extraction output before ID resolution and backend execution."""

    source_type: SourceType
    original_text: str
    intent: BusinessIntent = "UNKNOWN"
    customer_name: str | None = None
    supplier_name: str | None = None
    items: list[ExtractedItem] = Field(default_factory=list)
    payment: ExtractedPayment = Field(default_factory=ExtractedPayment)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    missing_fields: list[str] = Field(default_factory=list)
    ambiguous_fields: list[str] = Field(default_factory=list)
    needs_clarification: bool = False
    clarification_questions: list[str] = Field(default_factory=list)
    raw_llm_output: dict[str, Any] = Field(default_factory=dict)

    @field_validator("customer_name", "supplier_name")
    @classmethod
    def clean_optional_strings(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)


class EntityCandidate(BaseModel):
    """Candidate database record matched in read-only lookup mode."""

    entity_id: int = Field(gt=0)
    name: str
    match_score: float = Field(ge=0.0, le=1.0)
    extra: dict[str, Any] = Field(default_factory=dict)


class EntityMatch(BaseModel):
    """Read-only lookup result for a single customer or product name."""

    query_name: str
    status: ResolutionStatus
    resolved_id: int | None = Field(default=None, gt=0)
    candidates: list[EntityCandidate] = Field(default_factory=list)
    reason: str | None = None

    @model_validator(mode="after")
    def validate_resolution_consistency(self) -> "EntityMatch":
        if self.status == "matched" and self.resolved_id is None:
            raise ValueError("resolved_id is required when status is 'matched'")
        if self.status != "matched" and self.resolved_id is not None:
            raise ValueError("resolved_id must be None unless status is 'matched'")
        return self


class IDResolutionResult(BaseModel):
    """Aggregated read-only ID resolution status for extracted entities."""

    customer_match: EntityMatch | None = None
    product_matches: list[EntityMatch] = Field(default_factory=list)
    unresolved_fields: list[str] = Field(default_factory=list)
    ambiguous_fields: list[str] = Field(default_factory=list)
    needs_clarification: bool = False
    clarification_questions: list[str] = Field(default_factory=list)


class CopilotRunPayload(BaseModel):
    """Payload shape compatible with backend CopilotRunRequest (/copilot/run)."""

    raw_input: str = Field(min_length=1)
    input_type: str = Field(default="text", min_length=1)
    extracted_data: dict[str, Any] = Field(default_factory=dict)

    @field_validator("raw_input", "input_type")
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty")
        return cleaned


class InputProcessingResult(BaseModel):
    """Top-level output returned by the input_processing pipeline."""

    source_type: SourceType
    voice_result: VoiceTranscriptionResult | None = None
    ocr_result: ReceiptOCRResult | None = None
    extraction: StructuredExtractionResult
    id_resolution: IDResolutionResult | None = None
    ready_for_copilot: bool = False
    copilot_payload: CopilotRunPayload | None = None
    needs_clarification: bool = False
    clarification_questions: list[str] = Field(default_factory=list)
