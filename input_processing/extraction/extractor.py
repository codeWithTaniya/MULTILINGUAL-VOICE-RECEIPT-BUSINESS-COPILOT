"""Structured entity extraction from multilingual text, voice transcripts, and receipt OCR."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from input_processing.extraction.intent_detector import detect_intent
from input_processing.schemas import (
    ExtractedItem,
    ExtractedPayment,
    ReceiptOCRResult,
    SourceType,
    StructuredExtractionResult,
)

_AMOUNT_RE = re.compile(
    r"(?:₹|rs\.?|inr)\s*(\d+(?:\.\d{1,2})?)|(\d+(?:\.\d{1,2})?)\s*(?:rupees|rs\.?|inr)\b|(?:received|paid)\s+(\d+(?:\.\d{1,2})?)",
    re.IGNORECASE,
)
_SALE_ID_RE = re.compile(r"\bsale\s*(?:id|number|no\.?|#)?\s*(\d+)\b", re.IGNORECASE)
_QTY_PRODUCT_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(kg|g|gm|gram|l|ltr|liter|litre|ml|pcs|pc|piece|pieces|packet|packets|bag|bags|box|boxes|bottle|bottles|dozen)?\s+([a-zA-Z\u0900-\u097F][a-zA-Z\u0900-\u097F\s]{0,35}?)(?=\s+(?:de\s+do|stock\s+karo|kharida|bech|sold|sell|restock|at|@|for|ke|ka|ki|mein|se|ne|ko|,|\.|$)|$)",
    re.IGNORECASE,
)
_CUSTOMER_RE = re.compile(
    r"^([A-Z\u0900-\u097F][a-zA-Z\u0900-\u097F]+(?:\s+[A-Z\u0900-\u097F][a-zA-Z\u0900-\u097F]+)?)\s+(?:ko|ne|has|paid|bought|ka|ki)\b",
    re.IGNORECASE,
)
_UNIT_COST_RE = re.compile(
    r"(?:@|at|rate|cost|unit\s*cost|per\s+\w+)\s*(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d{1,2})?)",
    re.IGNORECASE,
)
_PAYMENT_METHOD_RE = re.compile(r"\b(cash|upi|card|bank|cheque|online|gpay|phonepe|paytm)\b", re.IGNORECASE)

_STOPWORDS = {
    "shop",
    "mein",
    "me",
    "the",
    "a",
    "an",
    "hello",
    "hi",
    "how",
    "what",
    "kitna",
    "kitne",
    "kitni",
}


def _to_decimal(value: str | None) -> Decimal | None:
    if not value:
        return None
    try:
        return Decimal(value)
    except (InvalidOperation, ValueError):
        return None


def extract_from_text(
    text: str,
    source_type: SourceType = "text",
) -> StructuredExtractionResult:
    """Extract canonical intent, customer, items, and payment from raw text."""
    cleaned = text.strip()
    intent = detect_intent(cleaned)

    customer_name: str | None = None
    cust_match = _CUSTOMER_RE.search(cleaned)
    if cust_match:
        candidate = cust_match.group(1).strip()
        if candidate.lower() not in _STOPWORDS:
            customer_name = candidate

    items: list[ExtractedItem] = []
    unit_cost_match = _UNIT_COST_RE.search(cleaned)
    parsed_unit_cost = _to_decimal(unit_cost_match.group(1)) if unit_cost_match else None

    if intent != "PAYMENT":
        for match in _QTY_PRODUCT_RE.finditer(cleaned):
            qty = _to_decimal(match.group(1))
            unit = match.group(2).lower() if match.group(2) else None
            product_name = match.group(3).strip(" ,.")
            if product_name.lower() in _STOPWORDS:
                continue
            items.append(
                ExtractedItem(
                    product_name=product_name,
                    quantity=qty,
                    unit=unit,
                    unit_cost=parsed_unit_cost if intent == "RESTOCK" else None,
                    confidence=0.85,
                )
            )

    # Fallback for QUERY like "Kitna rice stock bacha hai?"
    if intent == "QUERY" and not items:
        query_prod = re.search(
            r"\b(?:kitna|kitne|kitni|how\s+much|check)\s+([a-zA-Z\u0900-\u097F]+)",
            cleaned,
            re.IGNORECASE,
        )
        if query_prod:
            prod = query_prod.group(1).strip()
            if prod.lower() not in _STOPWORDS:
                items.append(ExtractedItem(product_name=prod, confidence=0.75))

    amount_match = _AMOUNT_RE.search(cleaned)
    amount = (
        _to_decimal(next((g for g in amount_match.groups() if g is not None), None))
        if amount_match
        else None
    )
    sale_id_match = _SALE_ID_RE.search(cleaned)
    sale_id = int(sale_id_match.group(1)) if sale_id_match else None
    pm_match = _PAYMENT_METHOD_RE.search(cleaned)
    payment_method = pm_match.group(1).lower() if pm_match else None

    payment = ExtractedPayment(
        amount=amount,
        payment_method=payment_method,
        sale_id=sale_id,
        confidence=0.85 if amount is not None else 1.0,
    )

    missing_fields: list[str] = []
    clarification_questions: list[str] = []

    if intent == "UNKNOWN":
        clarification_questions.append(
            "Could not determine business intent (SALE, RESTOCK, PAYMENT, or QUERY). Please clarify."
        )
    elif intent == "SALE":
        if not items or not items[0].product_name:
            missing_fields.append("items[0].product_name")
            clarification_questions.append("Which product was sold?")
        if not items or items[0].quantity is None:
            missing_fields.append("items[0].quantity")
            clarification_questions.append("What quantity was sold?")
    elif intent == "RESTOCK":
        if not items or not items[0].product_name:
            missing_fields.append("items[0].product_name")
            clarification_questions.append("Which product is being restocked?")
        if not items or items[0].quantity is None:
            missing_fields.append("items[0].quantity")
            clarification_questions.append("What quantity is being restocked?")
        if not items or items[0].unit_cost is None:
            missing_fields.append("items[0].unit_cost")
            clarification_questions.append("What is the unit cost for this restock?")
    elif intent == "PAYMENT":
        if payment.sale_id is None:
            missing_fields.append("payment.sale_id")
            clarification_questions.append("Which sale ID is this payment for?")
        if payment.amount is None:
            missing_fields.append("payment.amount")
            clarification_questions.append("What is the payment amount?")
        if not payment.payment_method:
            missing_fields.append("payment.payment_method")
            clarification_questions.append("What payment method was used (e.g., cash, upi, card)?")

    needs_clarification = bool(missing_fields or intent == "UNKNOWN")

    return StructuredExtractionResult(
        source_type=source_type,
        original_text=cleaned,
        intent=intent,
        customer_name=customer_name,
        supplier_name=None,
        items=items,
        payment=payment,
        confidence=0.85 if not needs_clarification else 0.6,
        missing_fields=missing_fields,
        needs_clarification=needs_clarification,
        clarification_questions=clarification_questions,
    )


def extract_from_ocr_result(ocr_result: ReceiptOCRResult) -> StructuredExtractionResult:
    """Convert a ReceiptOCRResult into a StructuredExtractionResult preserving all items."""
    intent = detect_intent(ocr_result.raw_text)
    if intent == "UNKNOWN" and ocr_result.line_items:
        intent = "RESTOCK" if ocr_result.supplier_name else "SALE"

    items: list[ExtractedItem] = []
    for line_item in ocr_result.line_items:
        is_reliable_restock_cost = (
            intent == "RESTOCK"
            and line_item.confidence >= 0.70
            and "raw_line" not in line_item.uncertain_fields
            and "unit_price" not in line_item.uncertain_fields
        )
        items.append(
            ExtractedItem(
                product_name=line_item.product_name,
                quantity=line_item.quantity,
                unit=line_item.unit,
                unit_price=line_item.unit_price,
                unit_cost=line_item.unit_price if is_reliable_restock_cost else None,
                line_total=line_item.line_total,
                confidence=line_item.confidence,
                uncertain_fields=list(line_item.uncertain_fields),
            )
        )

    missing_fields: list[str] = []
    clarification_questions: list[str] = []
    if ocr_result.needs_clarification and ocr_result.clarification_prompt:
        clarification_questions.append(ocr_result.clarification_prompt)
    if not items:
        missing_fields.append("items")
        clarification_questions.append("No receipt line items could be extracted. Please clarify.")

    return StructuredExtractionResult(
        source_type="receipt_ocr",
        original_text=ocr_result.raw_text,
        intent=intent,
        supplier_name=ocr_result.supplier_name,
        items=items,
        confidence=ocr_result.overall_confidence,
        missing_fields=missing_fields,
        needs_clarification=ocr_result.needs_clarification or bool(missing_fields),
        clarification_questions=clarification_questions,
    )
