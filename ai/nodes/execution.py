
import sys
from pathlib import Path
from decimal import Decimal

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.database.connection import SessionLocal
from app.services.sales_service import create_sale_service
from app.services.payment_service import create_payment_service
from app.services.restock_service import create_restock_service
from app.services.query_service import get_inventory_service


def execute_operation(state: dict) -> dict:
    if state.get("validation_errors"):
        return {
            "status": "BLOCKED",
            "execution_result": {
                "success": False,
                "message": "Validation failed."
            }
        }

    if state.get("intent") == "QUERY":
        db = SessionLocal()
        try:
            result = get_inventory_service(db)
            return {
                "status": "COMPLETED",
                "execution_result": result
            }
        except Exception as error:
            return {
                "status": "FAILED",
                "execution_result": {
                    "success": False,
                    "message": str(error)
                }
            }
        finally:
            db.close()

    if not state.get("approved", False):
        return {
            "status": "BLOCKED",
            "execution_result": {
                "success": False,
                "message": "Human approval is required."
            }
        }

    intent = state.get("intent")
    data = state.get("extracted_data", {})
    db = SessionLocal()

    try:
        if intent == "SALE":
            result = create_sale_service(
                db=db,
                customer_id=data.get("customer_id"),
                items=[{
                    "product_id": data["product_id"],
                    "quantity": data["quantity"]
                }]
            )

        elif intent == "PAYMENT":
            result = create_payment_service(
                db=db,
                sale_id=data["sale_id"],
                amount=Decimal(str(data["amount"])),
                payment_method=data.get("payment_method", "cash")
            )

        elif intent == "RESTOCK":
            result = create_restock_service(
                db=db,
                product_id=data["product_id"],
                quantity=data["quantity"],
                unit_cost=Decimal(str(data["unit_cost"]))
            )

        else:
            return {
                "status": "UNSUPPORTED",
                "execution_result": {
                    "success": False,
                    "message": "This operation is not connected yet."
                }
            }

        return {
            "status": "COMPLETED",
            "execution_result": result
        }

    except Exception as error:
        return {
            "status": "FAILED",
            "execution_result": {
                "success": False,
                "message": str(error)
            }
        }

    finally:
        db.close()
