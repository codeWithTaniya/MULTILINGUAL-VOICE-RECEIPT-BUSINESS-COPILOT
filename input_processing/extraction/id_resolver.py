"""Read-only database ID resolution for product and customer names."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sys
from typing import Iterator

from sqlalchemy.orm import Session

_BACKEND_DIR = str(Path(__file__).resolve().parents[2] / "backend")
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app.database.connection import SessionLocal
from app.models.customer import Customer
from app.models.product import Product
from input_processing.schemas import (
    EntityCandidate,
    EntityMatch,
    IDResolutionResult,
    StructuredExtractionResult,
)


@contextmanager
def _get_readonly_session(db: Session | None = None) -> Iterator[Session]:
    if db is not None:
        yield db
        return
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _match_records(
    query_name: str,
    records: list[tuple[int, str, dict]],
) -> EntityMatch:
    cleaned = query_name.strip()
    if not cleaned:
        return EntityMatch(
            query_name=query_name,
            status="skipped",
            reason="Empty name provided.",
        )

    lowered = cleaned.lower()

    # 1. Exact case-insensitive match
    exact_matches = [
        (eid, name, extra)
        for eid, name, extra in records
        if name.strip().lower() == lowered
    ]
    if len(exact_matches) == 1:
        eid, name, extra = exact_matches[0]
        return EntityMatch(
            query_name=cleaned,
            status="matched",
            resolved_id=eid,
            candidates=[
                EntityCandidate(entity_id=eid, name=name, match_score=1.0, extra=extra)
            ],
        )
    if len(exact_matches) > 1:
        return EntityMatch(
            query_name=cleaned,
            status="ambiguous",
            candidates=[
                EntityCandidate(entity_id=eid, name=name, match_score=1.0, extra=extra)
                for eid, name, extra in exact_matches
            ],
            reason=f"Multiple exact matches found for '{cleaned}'.",
        )

    # 2. Case-insensitive substring match (either query in name or name in query)
    partial_matches = [
        (eid, name, extra)
        for eid, name, extra in records
        if lowered in name.strip().lower() or name.strip().lower() in lowered
    ]
    if len(partial_matches) == 1:
        eid, name, extra = partial_matches[0]
        return EntityMatch(
            query_name=cleaned,
            status="matched",
            resolved_id=eid,
            candidates=[
                EntityCandidate(entity_id=eid, name=name, match_score=0.85, extra=extra)
            ],
        )
    if len(partial_matches) > 1:
        return EntityMatch(
            query_name=cleaned,
            status="ambiguous",
            candidates=[
                EntityCandidate(entity_id=eid, name=name, match_score=0.85, extra=extra)
                for eid, name, extra in partial_matches
            ],
            reason=f"Multiple partial matches found for '{cleaned}'.",
        )

    return EntityMatch(
        query_name=cleaned,
        status="not_found",
        reason=f"No matching record found for '{cleaned}'.",
    )


def resolve_product_name(product_name: str, db: Session | None = None) -> EntityMatch:
    """Resolve a product name to an existing product_id in read-only mode."""
    with _get_readonly_session(db) as session:
        products = session.query(Product).all()
        records = [
            (p.id, p.name, {"sku": p.sku, "unit": p.unit})
            for p in products
        ]
    return _match_records(product_name, records)


def resolve_customer_name(customer_name: str, db: Session | None = None) -> EntityMatch:
    """Resolve a customer name to an existing customer_id in read-only mode."""
    with _get_readonly_session(db) as session:
        customers = session.query(Customer).all()
        records = [
            (c.id, c.name, {"phone": c.phone})
            for c in customers
        ]
    return _match_records(customer_name, records)


def resolve_extraction_ids(
    extraction: StructuredExtractionResult,
    db: Session | None = None,
) -> IDResolutionResult:
    """Resolve customer and product names in a StructuredExtractionResult without mutating DB."""
    unresolved_fields: list[str] = []
    ambiguous_fields: list[str] = []
    clarification_questions: list[str] = []

    customer_match: EntityMatch | None = None
    if extraction.customer_name:
        customer_match = resolve_customer_name(extraction.customer_name, db=db)
        if customer_match.status == "not_found":
            unresolved_fields.append("customer_name")
            clarification_questions.append(
                f"Could not find customer '{extraction.customer_name}'. Please confirm the customer name."
            )
        elif customer_match.status == "ambiguous":
            ambiguous_fields.append("customer_name")
            names = ", ".join(c.name for c in customer_match.candidates)
            clarification_questions.append(
                f"Multiple customers match '{extraction.customer_name}': {names}. Which one did you mean?"
            )

    product_matches: list[EntityMatch] = []
    for idx, item in enumerate(extraction.items):
        if not item.product_name:
            continue
        match = resolve_product_name(item.product_name, db=db)
        product_matches.append(match)
        if match.status == "not_found":
            unresolved_fields.append(f"items[{idx}].product_name")
            clarification_questions.append(
                f"Could not find product '{item.product_name}'. Please confirm the product name."
            )
        elif match.status == "ambiguous":
            ambiguous_fields.append(f"items[{idx}].product_name")
            names = ", ".join(c.name for c in match.candidates)
            clarification_questions.append(
                f"Multiple products match '{item.product_name}': {names}. Which one did you mean?"
            )

    needs_clarification = bool(unresolved_fields or ambiguous_fields)
    return IDResolutionResult(
        customer_match=customer_match,
        product_matches=product_matches,
        unresolved_fields=unresolved_fields,
        ambiguous_fields=ambiguous_fields,
        needs_clarification=needs_clarification,
        clarification_questions=clarification_questions,
    )
