
from decimal import Decimal
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.sale import Sale
from app.models.payment import Payment
from app.models.transaction import Transaction


def create_payment_service(
    db: Session,
    sale_id: int,
    amount: Decimal,
    payment_method: str
):
    try:
        sale = db.get(Sale, sale_id)

        if not sale:
            raise ValueError("Sale not found")

        amount = Decimal(str(amount))

        if not amount.is_finite() or amount <= 0:
            raise ValueError("Payment amount must be greater than zero")
            raise ValueError("Sale not found")

        previous_payments = db.query(
            func.coalesce(func.sum(Payment.amount), 0)
        ).filter(
            Payment.sale_id == sale_id
        ).scalar()

        balance = sale.total_amount - Decimal(str(previous_payments))

        if amount > balance:
            raise ValueError(
                f"Payment exceeds outstanding balance of ₹{balance}"
            )

        new_payment = Payment(
            sale_id=sale_id,
            amount=amount,
            payment_method=payment_method
        )

        db.add(new_payment)
        db.flush()

        db.add(Transaction(
            transaction_type="PAYMENT",
            reference_id=new_payment.id,
            amount=amount,
            description=f"Payment received for Sale #{sale_id}"
        ))

        db.commit()

        return {
            "success": True,
            "payment_id": new_payment.id,
            "sale_id": sale_id,
            "amount": str(amount),
            "remaining_balance": str(balance - amount)
        }

    except Exception:
        db.rollback()
        raise

