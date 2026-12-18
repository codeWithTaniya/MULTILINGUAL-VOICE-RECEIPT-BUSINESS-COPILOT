
VALID_INTENTS = {"SALE", "PAYMENT", "RESTOCK", "QUERY"}


def detect_intent(state: dict) -> dict:
    """
    Prefer the canonical intent from input processing.
    Fall back to keyword detection for direct backend requests.
    """

    data = state.get("extracted_data", {})
    extracted_intent = data.get("intent")

    # Trust only recognized canonical intents.
    if extracted_intent in VALID_INTENTS:
        intent = extracted_intent
    else:
        raw_input = state.get("raw_input", "").lower().strip()

        if any(word in raw_input for word in [
            "payment", "paid", "received", "udhaar"
        ]):
            intent = "PAYMENT"

        elif any(word in raw_input for word in [
            "sell", "sold", "sale", "bought by customer"
        ]):
            intent = "SALE"

        elif any(word in raw_input for word in [
            "restock", "purchase", "bought stock", "new stock"
        ]):
            intent = "RESTOCK"

        elif any(word in raw_input for word in [
            "stock", "inventory", "balance", "how many"
        ]):
            intent = "QUERY"

        else:
            intent = "UNKNOWN"

    return {
        "intent": intent,
        "status": "INTENT_DETECTED"
    }
