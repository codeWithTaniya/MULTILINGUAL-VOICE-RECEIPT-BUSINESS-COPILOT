
from decimal import Decimal
from sqlalchemy.orm import Session

from app.models.sale import Sale
from app.models.sale_item import SaleItem
from app.models.product import Product
from app.models.customer import Customer
from app.models.transaction import Transaction


def create_sale_service(
    db: Session,
    customer_id: int | None,
    items: list[dict]
):
    try:
        if customer_id is not None:
            customer = db.get(Customer, customer_id)
            if not customer:
                raise ValueError("Customer not found")

        total = Decimal("0.00")
        sale_items = []

        for item in items:
            product = db.get(Product, item["product_id"])

            if not product:
                raise ValueError(
                    f"Product {item['product_id']} not found"
                )

            quantity = item["quantity"]

            if isinstance(quantity, bool) or not isinstance(quantity, int):
                raise ValueError("Sale quantity must be a whole number")

            if quantity <= 0:
                raise ValueError("Sale quantity must be greater than zero")

            if product.stock_quantity < quantity:
                raise ValueError(
                    f"Insufficient stock for {product.name}"
                )

            unit_price = product.selling_price
            line_total = unit_price * quantity
            total += line_total

            product.stock_quantity -= quantity

            sale_items.append({
                "product_id": product.id,
                "quantity": quantity,
                "unit_price": unit_price,
                "line_total": line_total
            })
        new_sale = Sale(
            customer_id=customer_id,
            total_amount=total
        )

        db.add(new_sale)
        db.flush()

        for item in sale_items:
            db.add(SaleItem(
                sale_id=new_sale.id,
                product_id=item["product_id"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                line_total=item["line_total"]
            ))

        db.add(Transaction(
            transaction_type="SALE",
            reference_id=new_sale.id,
            amount=total,
            description=f"Sale #{new_sale.id} created"
        ))

        db.commit()

        return {
            "success": True,
            "sale_id": new_sale.id,
            "id": new_sale.id,
            "customer_id": customer_id,
            "total_amount": total,
            "items": sale_items
        }

    except Exception:
        db.rollback()
        raise
