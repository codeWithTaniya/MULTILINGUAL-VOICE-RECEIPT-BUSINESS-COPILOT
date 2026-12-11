"""Map structured extraction and resolved IDs into backend-compatible CopilotRunPayload."""

from __future__ import annotations

from typing import Any

from input_processing.schemas import (
    CopilotRunPayload,
    IDResolutionResult,
    StructuredExtractionResult,
)


def build_copilot_payload(
    extraction: StructuredExtractionResult,
    id_resolution: IDResolutionResult | None = None,
) -> tuple[CopilotRunPayload | None, bool, list[str]]:
    """Build backend-ready CopilotRunPayload without executing any business logic.

    Returns:
        (payload, ready_for_copilot, clarification_questions)
    """
    questions: list[str] = list(extraction.clarification_questions)
    if id_resolution and id_resolution.needs_clarification:
        questions.extend(id_resolution.clarification_questions)

    intent = extraction.intent
    if intent == "UNKNOWN":
        return None, False, questions or ["Unable to determine intent."]

    if intent == "QUERY":
        payload = CopilotRunPayload(
            raw_input=extraction.original_text,
            input_type=extraction.source_type,
            extracted_data={
                "intent": "QUERY",
                "query_text": extraction.original_text,
            },
        )
        questions.append(
            "QUERY integration is pending compatibility confirmation with the LangGraph workflow."
        )
        return payload, False, questions

    # Multi-item receipts: preserve all items in extraction.items, but do not auto-execute
    # multiple sales/restocks against the single-product backend workflow.
    if len(extraction.items) > 1:
        questions.append(
            f"Detected {len(extraction.items)} items. Current backend workflow supports one item per request; multi-item orchestration is required."
        )
        return None, False, questions

    if extraction.needs_clarification or (id_resolution and id_resolution.needs_clarification):
        return None, False, questions

    first_product_id: int | None = None
    if id_resolution and id_resolution.product_matches:
        first_match = id_resolution.product_matches[0]
        if first_match.status == "matched":
            first_product_id = first_match.resolved_id

    extracted_data: dict[str, Any] = {}

    if intent == "SALE":
        if first_product_id is None or not extraction.items or extraction.items[0].quantity is None:
            return None, False, questions or ["Missing resolved product_id or quantity for SALE."]
        qty = extraction.items[0].quantity
        extracted_data = {
            "product_id": first_product_id,
            "quantity": int(qty) if qty == qty.to_integral_value() else float(qty),
        }
        if (
            id_resolution
            and id_resolution.customer_match
            and id_resolution.customer_match.status == "matched"
            and id_resolution.customer_match.resolved_id is not None
        ):
            extracted_data["customer_id"] = id_resolution.customer_match.resolved_id

        if extraction.payment.amount is not None:
            questions.append(
                "Combined SALE and partial PAYMENT detected. Payment metadata is preserved in extraction.payment, "
                "but separate payment orchestration or clarification is required before execution."
            )
            return None, False, questions

    elif intent == "RESTOCK":
        if (
            first_product_id is None
            or not extraction.items
            or extraction.items[0].quantity is None
            or extraction.items[0].unit_cost is None
        ):
            return None, False, questions or [
                "Missing resolved product_id, quantity, or unit_cost for RESTOCK."
            ]
        qty = extraction.items[0].quantity
        extracted_data = {
            "product_id": first_product_id,
            "quantity": int(qty),
            "unit_cost": float(extraction.items[0].unit_cost),
        }

    elif intent == "PAYMENT":
        payment = extraction.payment
        if payment.sale_id is None or payment.amount is None or not payment.payment_method:
            return None, False, questions or [
                "Missing sale_id, amount, or payment_method for PAYMENT."
            ]
        extracted_data = {
            "sale_id": payment.sale_id,
            "amount": float(payment.amount),
            "payment_method": payment.payment_method,
        }

    payload = CopilotRunPayload(
        raw_input=extraction.original_text,
        input_type=extraction.source_type,
        extracted_data=extracted_data,
    )
    return payload, True, questions
