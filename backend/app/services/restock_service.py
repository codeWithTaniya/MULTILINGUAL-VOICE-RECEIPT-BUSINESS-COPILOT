
from decimal import Decimal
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
            amount=unit_cost * quantity,
            description=f"Restocked {quantity} units of {product.name}"
        ))

        db.commit()

        return {
            "success": True,
            "restock_id": new_restock.id,
            "product_id": product_id,
            "quantity_added": quantity,
            "new_stock": product.stock_quantity,
            "total_cost": str(unit_cost * quantity)
        }

    except Exception:
        db.rollback()
        raise
