"""Tests for multilingual intent detection, read-only ID resolution, extraction, OCR, and voice integration."""

from __future__ import annotations

import io
from decimal import Decimal

import pytest
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import input_processing.extraction.id_resolver  # noqa: F401 - ensures backend/ is on sys.path
from app.database.connection import Base
from app.models.customer import Customer
from app.models.product import Product
from app.schemas.restock import RestockCreate
from input_processing.extraction.intent_detector import detect_intent
from input_processing.ocr.receipt_ocr import run_receipt_ocr
from input_processing.pipeline import (
    process_receipt_input,
    process_text_input,
    process_voice_input,
)
from input_processing.schemas import VoiceTranscriptionResult


@pytest.fixture()
def isolated_db():
    """Create an isolated in-memory SQLite database for read-only lookup tests."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        db.add_all(
            [
                Product(id=1, name="Rice", sku="RICE-01", selling_price=Decimal("60.00"), stock_quantity=50, unit="kg"),
                Product(id=2, name="Basmati Rice", sku="RICE-02", selling_price=Decimal("90.00"), stock_quantity=20, unit="kg"),
                Product(id=3, name="Sugar", sku="SUG-01", selling_price=Decimal("45.00"), stock_quantity=30, unit="kg"),
                Customer(id=1, name="Rahul", phone="9999999999"),
                Customer(id=2, name="Amit Sharma", phone="8888888888"),
                Customer(id=3, name="Amit Verma", phone="7777777777"),
            ]
        )
        db.commit()
        yield db
    finally:
        db.close()
        engine.dispose()


def test_intent_detection_multilingual():
    # Hinglish
    assert detect_intent("Rahul ko 2 kg rice de do, usne ₹50 diye hain.") == "SALE"
    assert detect_intent("Shop mein 20 kg chawal stock karo.") == "RESTOCK"
    assert detect_intent("Rahul ne ₹100 de diye.") == "PAYMENT"
    assert detect_intent("Kitna rice stock bacha hai?") == "QUERY"
    # English
    assert detect_intent("Sell 2 kg sugar to Rahul") == "SALE"
    assert detect_intent("Restock 10 kg sugar") == "RESTOCK"
    assert detect_intent("Paid ₹100 for sale 5") == "PAYMENT"
    assert detect_intent("How much rice is remaining?") == "QUERY"
    assert detect_intent("Hello, how are you?") == "UNKNOWN"
    # Hindi (Devanagari)
    assert detect_intent("राहुल को 2 किलो चावल दे दो") == "SALE"
    assert detect_intent("दुकान में 20 किलो चावल स्टॉक करो") == "RESTOCK"
    assert detect_intent("राहुल ने ₹100 दे दिए") == "PAYMENT"
    assert detect_intent("कितना चावल बचा है?") == "QUERY"


def test_sale_mapping_and_id_resolution(isolated_db):
    # Pure SALE with matched customer -> includes customer_id
    pure_sale = process_text_input("Rahul ko 2 kg rice de do.", db=isolated_db)
    assert pure_sale.extraction.intent == "SALE"
    assert pure_sale.id_resolution.customer_match.resolved_id == 1
    assert pure_sale.id_resolution.product_matches[0].resolved_id == 1
    assert pure_sale.ready_for_copilot is True
    assert pure_sale.copilot_payload.extracted_data == {
    "intent": "SALE",
    "product_id": 1,
    "quantity": 2,
    "customer_id": 1,
    }

    # Pure SALE without customer -> customer_id not guessed or included
    no_cust_sale = process_text_input("2 kg rice de do.", db=isolated_db)
    assert no_cust_sale.ready_for_copilot is True
    assert no_cust_sale.copilot_payload.extracted_data == {
    "intent": "SALE",
    "product_id": 1,
    "quantity": 2,
}

def test_fractional_sale_quantity_requires_clarification(isolated_db):
    result = process_text_input("Sell 0.5 kg rice", db=isolated_db)

    assert result.extraction.intent == "SALE"
    assert result.ready_for_copilot is False
    assert result.copilot_payload is None
    assert result.needs_clarification is True
    assert any(
        "SALE quantity must be a whole number" in question
        for question in result.clarification_questions
    )

def test_combined_sale_and_partial_payment_preserves_payment(isolated_db):
    result = process_text_input("Rahul ko 2 kg rice de do, usne ₹50 diye hain.", db=isolated_db)
    assert result.extraction.intent == "SALE"
    assert result.extraction.items[0].product_name == "rice"
    assert result.extraction.items[0].quantity == Decimal("2")
    assert result.extraction.payment.amount == Decimal("50")
    assert result.extraction.payment.payment_method is None
    assert result.ready_for_copilot is False
    assert result.copilot_payload is None
    assert result.needs_clarification is True
    assert any("partial PAYMENT" in q for q in result.clarification_questions)


def test_payment_method_specified_vs_unspecified(isolated_db):
    specified = process_text_input("Paid ₹250 upi for sale 5", db=isolated_db)
    assert specified.extraction.intent == "PAYMENT"
    assert specified.extraction.payment.payment_method == "upi"
    assert specified.ready_for_copilot is True
    assert specified.copilot_payload.extracted_data["payment_method"] == "upi"

    unspecified = process_text_input("Paid ₹250 for sale 5", db=isolated_db)
    assert unspecified.extraction.intent == "PAYMENT"
    assert unspecified.extraction.payment.payment_method is None
    assert unspecified.ready_for_copilot is False
    assert unspecified.copilot_payload is None
    assert unspecified.needs_clarification is True
    assert "payment.payment_method" in unspecified.extraction.missing_fields


def test_ambiguous_and_case_insensitive_entity_resolution(isolated_db):
    from input_processing.extraction.id_resolver import (
        resolve_customer_name,
        resolve_product_name,
    )

    # Case-insensitive exact match
    exact_ci = resolve_product_name("rIcE", db=isolated_db)
    assert exact_ci.status == "matched"
    assert exact_ci.resolved_id == 1

    # Ambiguous product substring match (add Brown Rice so "rice" substring hits multiple if not exact, or query "mati" / "Rice" etc.)
    isolated_db.add(Product(id=4, name="Brown Rice", sku="RICE-03", selling_price=Decimal("80.00"), stock_quantity=10, unit="kg"))
    isolated_db.commit()

    # Exact "Rice" still resolves cleanly to ID 1
    assert resolve_product_name("Rice", db=isolated_db).resolved_id == 1

    # Overlapping substring "Basmati" resolves to ID 2, while "RICE" exact matches ID 1;
    # Querying a shared substring like "am" or "Amit" for customers hits both Amit Sharma and Amit Verma
    ambig_cust = resolve_customer_name("Amit", db=isolated_db)
    assert ambig_cust.status == "ambiguous"
    assert ambig_cust.resolved_id is None
    assert len(ambig_cust.candidates) == 2

    # Overlapping product substring "i" or "ice" -> let's test "Sugar" exact vs "Saffron" not_found
    assert resolve_product_name("Saffron", db=isolated_db).status == "not_found"


def test_ambiguous_product_substring_matching():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from input_processing.extraction.id_resolver import resolve_product_name

    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        db.add_all(
            [
                Product(id=1, name="Basmati Rice", sku="RICE-B1", selling_price=Decimal("90.00"), stock_quantity=20, unit="kg"),
                Product(id=2, name="Brown Rice", sku="RICE-B2", selling_price=Decimal("80.00"), stock_quantity=15, unit="kg"),
            ]
        )
        db.commit()

        match = resolve_product_name("Rice", db=db)
        assert match.status == "ambiguous"
        assert match.resolved_id is None
        assert len(match.candidates) == 2
        assert {c.name for c in match.candidates} == {"Basmati Rice", "Brown Rice"}
    finally:
        db.close()
        engine.dispose()


def test_mixed_intent_query_and_action_requires_clarification(isolated_db):
    # Action commands with query keywords must resolve to the clear action
    assert detect_intent("Check stock and add 10 packets") == "RESTOCK"
    assert detect_intent("How many packets? Add 5 more") == "RESTOCK"
    assert detect_intent("Add 10 Parle-G packets") == "RESTOCK"
    assert detect_intent("How much balance is left?") == "QUERY"
    assert detect_intent("Sold 2 Parle-G packets") == "SALE"
    assert detect_intent("Customer paid 100 rupees") == "PAYMENT"

    # Conflicting actions (RESTOCK + SALE) must return UNKNOWN and require clarification
    conflicting = process_text_input("Sell 2 kg rice and restock 5 kg sugar", db=isolated_db)
    assert conflicting.extraction.intent == "UNKNOWN"
    assert conflicting.ready_for_copilot is False
    assert conflicting.copilot_payload is None
    assert conflicting.needs_clarification is True


def test_sale_vs_payment_reference_regression(isolated_db):
    p1 = process_text_input("Payment for sale number 123 received.", db=isolated_db)
    assert p1.extraction.intent == "PAYMENT"
    assert p1.extraction.payment.sale_id == 123

    p2 = process_text_input("Sale #123 ka payment mila.", db=isolated_db)
    assert p2.extraction.intent == "PAYMENT"
    assert p2.extraction.payment.sale_id == 123

    p3 = process_text_input("Received 500 for sale 123", db=isolated_db)
    assert p3.extraction.intent == "PAYMENT"
    assert p3.extraction.payment.sale_id == 123
    assert p3.extraction.payment.amount == Decimal("500")

    p4 = process_text_input("Customer paid 200 rupees for sale number 45", db=isolated_db)
    assert p4.extraction.intent == "PAYMENT"
    assert p4.extraction.payment.sale_id == 45
    assert p4.extraction.payment.amount == Decimal("200")

    s1 = process_text_input("Rahul ko 2 kg rice de do, usne ₹50 diye hain.", db=isolated_db)
    assert s1.extraction.intent == "SALE"
    assert s1.ready_for_copilot is False
    assert s1.copilot_payload is None
    assert s1.needs_clarification is True


def test_partial_name_does_not_auto_resolve(isolated_db):
    from input_processing.extraction.id_resolver import (
        resolve_customer_name,
        resolve_product_name,
    )

    isolated_db.add(Customer(id=4, name="Rajesh", phone="6666666666"))
    isolated_db.commit()

    # Partial customer "Raj" must NOT auto-resolve to "Rajesh"
    raj = resolve_customer_name("Raj", db=isolated_db)
    assert raj.status == "ambiguous"
    assert raj.resolved_id is None
    assert len(raj.candidates) == 1
    assert raj.candidates[0].name == "Rajesh"

    # Partial product "Basmati" must NOT auto-resolve to "Basmati Rice"
    basmati = resolve_product_name("Basmati", db=isolated_db)
    assert basmati.status == "ambiguous"
    assert basmati.resolved_id is None
    assert len(basmati.candidates) == 1
    assert basmati.candidates[0].name == "Basmati Rice"

    # Exact case-insensitive matches still resolve normally
    assert resolve_customer_name("rajesh", db=isolated_db).resolved_id == 4
    assert resolve_product_name("basmati rice", db=isolated_db).resolved_id == 2

    # Explicit no-match customer case
    no_cust = resolve_customer_name("Unknown Customer", db=isolated_db)
    assert no_cust.status == "not_found"
    assert no_cust.resolved_id is None


def test_ocr_selling_price_not_mapped_to_unit_cost():
    from input_processing.extraction.extractor import extract_from_ocr_result
    from input_processing.schemas import ReceiptLineItemOCR, ReceiptOCRResult

    ocr_sale = ReceiptOCRResult(
        raw_text="Rice 2 kg 60",
        overall_confidence=0.95,
        line_items=[
            ReceiptLineItemOCR(
                line_index=0,
                raw_line="Rice 2 kg 60",
                product_name="Rice",
                quantity=Decimal("2"),
                unit="kg",
                unit_price=Decimal("60"),
                confidence=0.95,
            )
        ],
    )
    extracted = extract_from_ocr_result(ocr_sale)
    assert extracted.intent == "SALE"
    assert extracted.items[0].unit_price == Decimal("60")
    assert extracted.items[0].unit_cost is None


def test_payment_mapping(isolated_db):
    result = process_text_input("Paid ₹10.00 cash for sale 5", db=isolated_db)
    assert result.extraction.intent == "PAYMENT"
    assert result.ready_for_copilot is True
    assert result.copilot_payload.extracted_data == {
    "intent": "PAYMENT",
    "sale_id": 5,
    "amount": "10.00",
    "payment_method": "cash",
}


def test_restock_mapping_matches_restock_create_schema(isolated_db):
    result = process_text_input("Shop mein 20 kg rice stock karo at ₹45.50", db=isolated_db)
    assert result.extraction.intent == "RESTOCK"
    assert result.ready_for_copilot is True
    data = result.copilot_payload.extracted_data
    validated = RestockCreate(**data)
    assert validated.product_id == 1
    assert validated.quantity == 20
    assert validated.unit_cost == Decimal("45.50")


def test_missing_and_ambiguous_database_matches(isolated_db):
    missing = process_text_input("2 kg saffron de do", db=isolated_db)
    assert missing.ready_for_copilot is False
    assert missing.needs_clarification is True
    assert missing.id_resolution.product_matches[0].status == "not_found"

    ambiguous = process_text_input("Amit ne ₹100 de diye", db=isolated_db)
    assert ambiguous.ready_for_copilot is False
    assert ambiguous.needs_clarification is True
    assert ambiguous.id_resolution.customer_match.status == "ambiguous"
    assert len(ambiguous.id_resolution.customer_match.candidates) == 2


def test_no_unintended_db_writes(isolated_db):
    before_products = isolated_db.query(Product).count()
    before_customers = isolated_db.query(Customer).count()
    process_text_input("2 kg saffron de do", db=isolated_db)
    assert isolated_db.query(Product).count() == before_products
    assert isolated_db.query(Customer).count() == before_customers


def test_voice_integration_low_confidence(isolated_db):
    voice_res = VoiceTranscriptionResult(
        original_transcript="Rahul ko 2 kg rice de do",
        detected_languages=["hi", "en"],
        is_code_switched=True,
        confidence=0.45,
        needs_clarification=True,
        clarification_prompt="Audio was unclear. Please confirm.",
    )
    result = process_voice_input(voice_res, db=isolated_db)
    assert result.source_type == "voice"
    assert result.voice_result.original_transcript == "Rahul ko 2 kg rice de do"
    assert result.ready_for_copilot is False
    assert result.needs_clarification is True
    assert "Audio was unclear. Please confirm." in result.clarification_questions


def test_ocr_multi_item_and_uncertainty(isolated_db):
    img = Image.new("RGB", (200, 100), color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    img_bytes = buf.getvalue()

    def mock_multi_ocr(_img):
        return (
            [
                ([[0, 0], [10, 0], [10, 10], [0, 10]], "Rice 2 kg 60", 0.95),
                ([[0, 20], [10, 20], [10, 30], [0, 30]], "Sugar 1 kg 45", 0.92),
            ],
            0.01,
        )

    multi_res = process_receipt_input(img_bytes, db=isolated_db, ocr_engine=mock_multi_ocr)
    assert len(multi_res.extraction.items) == 2
    assert multi_res.ready_for_copilot is False
    assert any("multi-item orchestration" in q for q in multi_res.clarification_questions)

    def mock_uncertain_ocr(_img):
        return (
            [
                ([[0, 0], [10, 0], [10, 10], [0, 10]], "Ric 2 kg ???", 0.45),
            ],
            0.01,
        )

    uncertain_ocr = run_receipt_ocr(img_bytes, ocr_engine=mock_uncertain_ocr)
    assert uncertain_ocr.needs_clarification is True
    assert "Ric 2 kg ???" in uncertain_ocr.unreadable_regions


def test_payment_missing_sale_id_requires_clarification(isolated_db):
    result = process_text_input("Rahul ne ₹100 de diye.", db=isolated_db)
    assert result.extraction.intent == "PAYMENT"
    assert result.ready_for_copilot is False
    assert result.copilot_payload is None
    assert result.needs_clarification is True
    assert "payment.sale_id" in result.extraction.missing_fields


def test_restock_missing_unit_cost_requires_clarification(isolated_db):
    result = process_text_input("Shop mein 20 kg rice stock karo.", db=isolated_db)
    assert result.extraction.intent == "RESTOCK"
    assert result.ready_for_copilot is False
    assert result.copilot_payload is None
    assert result.needs_clarification is True
    assert "items[0].unit_cost" in result.extraction.missing_fields


def test_query_and_unknown_end_to_end(isolated_db):
    query_res = process_text_input("Kitna rice stock bacha hai?", db=isolated_db)
    assert query_res.extraction.intent == "QUERY"
    assert query_res.ready_for_copilot is True
    assert query_res.copilot_payload.extracted_data["intent"] == "QUERY"
    assert query_res.copilot_payload is not None
    assert query_res.copilot_payload.extracted_data["intent"] == "QUERY"

    unknown_res = process_text_input("Hello, how are you?", db=isolated_db)
    assert unknown_res.extraction.intent == "UNKNOWN"
    assert unknown_res.ready_for_copilot is False
    assert unknown_res.copilot_payload is None
    assert unknown_res.needs_clarification is True

@pytest.mark.integration
def test_real_rapidocr_integration(isolated_db):
    import os
    from PIL import ImageDraw

    if os.getenv("RUN_REAL_INTEGRATION_TESTS") != "1":
        pytest.skip("Set RUN_REAL_INTEGRATION_TESTS=1 to run real OCR integration test.")

    img = Image.new("RGB", (400, 120), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((20, 30), "Rice 2 kg 60", fill="black")
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    result = process_receipt_input(buf.getvalue(), db=isolated_db)
    assert result.source_type == "receipt_ocr"
    assert result.ocr_result is not None
    assert isinstance(result.ocr_result.raw_text, str)


@pytest.mark.integration
def test_real_faster_whisper_integration():
    import os
    import wave
    from input_processing.voice.transcriber import transcribe_audio_bytes

    if os.getenv("RUN_REAL_INTEGRATION_TESTS") != "1":
        pytest.skip("Set RUN_REAL_INTEGRATION_TESTS=1 to run real Faster-Whisper integration test.")

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 16000)

    result = transcribe_audio_bytes(buf.getvalue(), filename="silence.wav")
    assert result.original_transcript is not None
    assert 0.0 <= result.confidence <= 1.0

@pytest.mark.parametrize("uncertain_field", ["product_name", "quantity"])
def test_uncertain_ocr_fields_block_copilot(isolated_db, uncertain_field):
    from input_processing.pipeline import process_receipt_ocr_result
    from input_processing.schemas import ReceiptLineItemOCR, ReceiptOCRResult

    ocr_result = ReceiptOCRResult(
        raw_text="Rice 2 kg 60",
        overall_confidence=0.95,
        line_items=[
            ReceiptLineItemOCR(
                line_index=0,
                raw_line="Rice 2 kg 60",
                product_name="Rice",
                quantity=Decimal("2"),
                unit="kg",
                unit_price=Decimal("60"),
                confidence=0.95,
                uncertain_fields=[uncertain_field],
            )
        ],
        needs_clarification=False,
    )

    result = process_receipt_ocr_result(ocr_result, db=isolated_db)

    assert result.ready_for_copilot is False
    assert result.copilot_payload is None
    assert result.needs_clarification is True
    assert any(
        "product names or quantities are uncertain" in question
        for question in result.clarification_questions
    )
