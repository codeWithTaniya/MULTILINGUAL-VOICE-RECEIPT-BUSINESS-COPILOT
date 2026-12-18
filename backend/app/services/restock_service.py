
from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from app.models.product import Product
from app.models.restock import Restock
from app.models.transaction import Transaction


def create_restock_service(
    db: Session,
    product_id: int,
    quantity: int,
    unit_cost: Decimal
):
    try:
        product = db.get(Product, product_id)

        if not product:
            raise ValueError("Product not found")

        # Validate quantity before changing stock.
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise ValueError("Restock quantity must be a whole number")

        if quantity <= 0:
            raise ValueError("Restock quantity must be greater than zero")

        # Validate cost before creating database records.
        try:
            unit_cost = Decimal(str(unit_cost))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError("Invalid unit cost")

        if not unit_cost.is_finite() or unit_cost <= 0:
            raise ValueError("Unit cost must be greater than zero")

        total_cost = unit_cost * quantity

        product.stock_quantity += quantity

        new_restock = Restock(
            product_id=product_id,
            quantity=quantity,
            unit_cost=unit_cost
        )

        db.add(new_restock)
        db.flush()

        db.add(Transaction(
            transaction_type="RESTOCK",
            reference_id=new_restock.id,
            amount=total_cost,
            description=f"Restocked {quantity} units of {product.name}"
        ))

        db.commit()

        return {
            "success": True,
            "restock_id": new_restock.id,
            "product_id": product_id,
            "quantity_added": quantity,
            "new_stock": product.stock_quantity,
            "total_cost": str(total_cost)
        }

    except Exception:
        db.rollback()
        raise
