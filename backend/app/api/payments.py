from app.models.customer import Customer
from decimal import Decimal
from app.models.transaction import Transaction

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.connection import get_db
from app.models.payment import Payment
from app.models.sale import Sale
from app.schemas.payment import PaymentCreate, PaymentResponse


router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("/", response_model=PaymentResponse)
def create_payment(
    payment_data: PaymentCreate,
    db: Session = Depends(get_db)
):
    try:
        sale = db.get(Sale, payment_data.sale_id)

        if not sale:
            raise HTTPException(
                status_code=404,
                detail="Sale not found"
            )

        paid_amount = db.query(
            func.coalesce(func.sum(Payment.amount), 0)
        ).filter(
            Payment.sale_id == payment_data.sale_id
        ).scalar()

        remaining = sale.total_amount - paid_amount

        if payment_data.amount > remaining:
            raise HTTPException(
                status_code=400,
                detail="Payment exceeds outstanding amount"
            )

        new_payment = Payment(
            sale_id=payment_data.sale_id,
            amount=payment_data.amount,
            payment_method=payment_data.payment_method
        )

        db.add(new_payment)
        db.flush()

        db.add(Transaction(
            transaction_type="PAYMENT",
            reference_id=new_payment.id,
            amount=payment_data.amount,
            description=f"Payment received for Sale #{payment_data.sale_id}"
        ))

        db.commit()
        db.refresh(new_payment)

        return new_payment

    except Exception:
        db.rollback()
        raise



@router.get("/sale/{sale_id}/balance")
def get_sale_balance(
    sale_id: int,
    db: Session = Depends(get_db)
):
    sale = db.get(Sale, sale_id)

    if not sale:
        raise HTTPException(
            status_code=404,
            detail="Sale not found"
        )

    paid_amount = db.query(
        func.coalesce(func.sum(Payment.amount), 0)
    ).filter(
        Payment.sale_id == sale_id
    ).scalar()

    remaining = sale.total_amount - paid_amount

    return {
        "sale_id": sale_id,
        "total_amount": sale.total_amount,
        "paid_amount": paid_amount,
        "remaining_amount": remaining
    }



@router.get("/customer/{customer_id}/balance")
def get_customer_balance(
    customer_id: int,
    db: Session = Depends(get_db)
):
    customer = db.get(Customer, customer_id)

    if not customer:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    sales = db.query(Sale).filter(
        Sale.customer_id == customer_id
    ).all()

    total_amount = Decimal("0.00")
    total_paid = Decimal("0.00")

    for sale in sales:
        paid = db.query(
            func.coalesce(func.sum(Payment.amount), 0)
        ).filter(
            Payment.sale_id == sale.id
        ).scalar()

        total_amount += sale.total_amount
        total_paid += paid

    return {
        "customer_id": customer_id,
        "customer_name": customer.name,
        "total_sales": total_amount,
        "total_paid": total_paid,
        "total_udhaar": total_amount - total_paid
    }
