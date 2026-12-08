
from decimal import Decimal
from app.models.transaction import Transaction
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.sale import Sale
from app.models.sale_item import SaleItem
from app.models.product import Product
from app.models.customer import Customer
from app.schemas.sale import SaleCreate, SaleResponse


router = APIRouter(prefix="/sales", tags=["Sales"])


@router.post("/", response_model=SaleResponse)
def create_sale(
    sale_data: SaleCreate,
    db: Session = Depends(get_db)
):
    try:
        # Validate customer
        if sale_data.customer_id is not None:
            customer = db.get(Customer, sale_data.customer_id)

            if not customer:
                raise HTTPException(
                    status_code=404,
                    detail="Customer not found"
                )

        total = Decimal("0.00")
        sale_items = []

        # Validate products and calculate total
        for item in sale_data.items:
            product = db.get(Product, item.product_id)

            if not product:
                raise HTTPException(
                    status_code=404,
                    detail=f"Product {item.product_id} not found"
                )

            if product.stock_quantity < item.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for {product.name}"
                )

            unit_price = product.selling_price
            line_total = unit_price * item.quantity
            total += line_total

            product.stock_quantity -= item.quantity

            sale_items.append({
                "product": product,
                "quantity": item.quantity,
                "unit_price": unit_price,
                "line_total": line_total
            })

        # Create sale record
        new_sale = Sale(
            customer_id=sale_data.customer_id,
            total_amount=total
        )

        db.add(new_sale)
        db.flush()
        
        db.add(Transaction(
        transaction_type="SALE",
        reference_id=new_sale.id,
        amount=total,
        description=f"Sale #{new_sale.id} created"
    ))

        # Create individual sale item records
        response_items = []

        for item in sale_items:
            sale_item = SaleItem(
                sale_id=new_sale.id,
                product_id=item["product"].id,
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                line_total=item["line_total"]
            )

            db.add(sale_item)

            response_items.append({
                "product_id": item["product"].id,
                "quantity": item["quantity"],
                "unit_price": item["unit_price"],
                "line_total": item["line_total"]
            })

        db.commit()

        return {
            "id": new_sale.id,
            "customer_id": new_sale.customer_id,
            "total_amount": new_sale.total_amount,
            "items": response_items
        }

    except Exception:
        db.rollback()
        raise
