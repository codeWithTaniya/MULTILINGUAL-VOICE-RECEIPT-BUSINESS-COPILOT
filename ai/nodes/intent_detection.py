
def detect_intent(state: dict) -> dict:
    """
    Identifies the business operation requested by the shopkeeper.
    """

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
