
def validate_input(state: dict) -> dict:
    """
    Checks whether the input contains enough information
    to proceed with a business operation.
    """

    intent = state.get("intent", "UNKNOWN")
    errors = []

    if intent == "UNKNOWN":
        errors.append("Could not identify the business operation.")

    extracted_data = state.get("extracted_data", {})

    if intent in ["SALE", "RESTOCK"]:
        if not extracted_data.get("product_id"):
            errors.append("Product ID is missing.")

        if not extracted_data.get("quantity"):
            errors.append("Quantity is missing.")

    if intent == "RESTOCK":
        if not extracted_data.get("unit_cost"):
            errors.append("Unit cost is missing.")

    if intent == "PAYMENT":
        if not extracted_data.get("sale_id"):
            errors.append("Sale ID is missing.")

        if not extracted_data.get("amount"):
            errors.append("Payment amount is missing.")

    return {
        "validation_errors": errors,
        "status": "VALIDATION_FAILED" if errors else "VALIDATION_PASSED"
    }
