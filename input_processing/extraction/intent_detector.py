"""Multilingual canonical intent detection for English, Hindi, and Hinglish."""

from __future__ import annotations

import re

from input_processing.schemas import BusinessIntent

_QUERY_PATTERNS = (
    r"\bkitna\b",
    r"\bkitne\b",
    r"\bkitni\b",
    r"\bbacha\s+hai\b",
    r"\bstock\s+hai\b",
    r"\bhow\s+much\b",
    r"\bhow\s+many\b",
    r"\bcheck\b",
    r"\bbalance\b",
    r"\bstatus\b",
    r"\bremaining\b",
    r"\bleft\b",
    r"\bavailable\b",
    r"\binventory\b",
    r"कितना",
    r"कितने",
    r"कितनी",
    r"बचा\s+है",
    r"स्टॉक\s+है",
)

_RESTOCK_PATTERNS = (
    r"\brestock\b",
    r"\bstock\s+karo\b",
    r"\bstock\s+mein\b",
    r"\badd\s+stock\b",
    r"\badd\s+\d+",
    r"\bmaal\s+mangao\b",
    r"\bmaal\s+aaya\b",
    r"\bpurchase\b",
    r"\bsupplier\b",
    r"\bwholesale\b",
    r"\bprocure\b",
    r"स्टॉक\s+करो",
    r"रीस्टॉक",
    r"माल\s+आया",
    r"खरीदा",
)

_SALE_PATTERNS = (
    r"\bde\s+do\b",
    r"\bdo\s+do\b",
    r"\bbech\b",
    r"\bbecha\b",
    r"\bsell\b",
    r"\bsold\b",
    r"\bsale\b",
    r"\bbuy\b",
    r"\bbought\b",
    r"\ble\s+gaya\b",
    r"\bchahiye\b",
    r"\bko\s+\d+",
    r"दे\s+दो",
    r"बेच",
    r"बेचा",
    r"ले\s+गया",
    r"चाहिए",
)

_PAYMENT_PATTERNS = (
    r"\bde\s+diye\b",
    r"\bdiya\s+hai\b",
    r"\bdiye\s+hain\b",
    r"\bpaid\b",
    r"\bpayment\b",
    r"\bpay\b",
    r"\bjama\b",
    r"\bchuka\b",
    r"\breceived\b",
    r"\bvasool\b",
    r"\budhaar\s+chuka\b",
    r"दे\s+दिए",
    r"दिया\s+है",
    r"दिए\s+हैं",
    r"पेमेंट",
    r"जमा",
)


def _matches_any(text: str, patterns: tuple[str, ...]) -> bool:
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)


def detect_intent(text: str | None) -> BusinessIntent:
    """Detect canonical uppercase BusinessIntent from English, Hindi, or Hinglish text."""
    if not text or not text.strip():
        return "UNKNOWN"

    normalized = text.strip().lower()

    has_query = _matches_any(normalized, _QUERY_PATTERNS)
    has_restock = _matches_any(normalized, _RESTOCK_PATTERNS)
    has_sale = _matches_any(normalized, _SALE_PATTERNS)
    has_payment = _matches_any(normalized, _PAYMENT_PATTERNS)

    # Conflicting action intents -> UNKNOWN (require clarification)
    if has_restock and has_sale:
        return "UNKNOWN"

    # Clear action intents take precedence over QUERY keywords (e.g. "Check stock and add 10 packets")
    if has_restock:
        return "RESTOCK"

    # Sale vs Payment: if both appear (e.g., "Rahul ko 2 kg rice de do, usne ₹50 diye hain"),
    # SALE takes precedence, UNLESS "sale <id>" is just a payment reference.
    if has_payment and re.search(r"\bsale\s*(?:id|number|no\.?|#)?\s*\d+\b", normalized):
        return "PAYMENT"
    if has_sale:
        return "SALE"
    if has_payment:
        return "PAYMENT"

    if has_query:
        return "QUERY"

    return "UNKNOWN"
