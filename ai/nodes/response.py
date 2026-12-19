
def generate_response(state: dict) -> dict:
    status = state.get("status", "")
    errors = state.get("validation_errors", [])
    intent = state.get("intent", "UNKNOWN")
    result = state.get("execution_result", {})

    if errors:
        response = "I need more information: " + " ".join(errors)

    elif status == "COMPLETED" and intent == "QUERY":
        products = result.get("products", [])

        if not products:
            response = "No products were found in the inventory."
        else:
            lines = ["Here is your current inventory:"]
            for product in products:
                lines.append(
                    f"{product['name']}: "
                    f"{product['stock_quantity']} {product['unit']} "
                    f"(Selling price: ₹{product['selling_price']})"
                )
            response = "\n".join(lines)

    elif status == "COMPLETED" and intent == "RESTOCK":
        response = (
            f"Restocked {result.get('quantity_added')} units successfully. "
            f"New stock: {result.get('new_stock')}. "
            f"Total cost: ₹{result.get('total_cost')}."
        )

    elif status == "COMPLETED" and intent == "PAYMENT":
        response = (
            f"Payment of ₹{result.get('amount')} received "
            f"for Sale #{result.get('sale_id')}. "
            f"Remaining balance: ₹{result.get('remaining_balance')}."
        )

    elif status == "COMPLETED" and intent == "SALE":
        response = (
            f"Sale #{result.get('sale_id')} completed successfully. "
            f"Total: ₹{result.get('total_amount')}."
        )

    elif status == "FAILED":
        response = f"Operation failed: {result.get('message')}"

    elif status == "PENDING_APPROVAL":
        response = f"Your {intent.lower()} request is ready for approval."

    elif status == "APPROVED":
        response = "Your request has passed the approval stage."

    else:
        response = "I could not process your request."

    return {"response": response}
