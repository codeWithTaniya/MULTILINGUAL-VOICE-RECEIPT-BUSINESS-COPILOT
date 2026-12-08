
from langgraph.types import interrupt


def human_approval(state: dict) -> dict:
    """
    Pauses the workflow until a human approves or rejects
    a business operation.
    """

    intent = state.get("intent", "UNKNOWN")
    errors = state.get("validation_errors", [])

    if errors:
        return {
            "requires_approval": False,
            "approved": False,
            "status": "BLOCKED"
        }

    if intent in ["SALE", "PAYMENT", "RESTOCK"]:

        decision = interrupt({
            "message": f"Approval required for {intent}",
            "intent": intent,
            "extracted_data": state.get("extracted_data", {})
        })

        return {
            "requires_approval": True,
            "approved": decision is True,
            "status": "APPROVED" if decision is True else "REJECTED"
        }

    return {
        "requires_approval": False,
        "approved": False,
        "status": "NO_APPROVAL_REQUIRED"
    }
