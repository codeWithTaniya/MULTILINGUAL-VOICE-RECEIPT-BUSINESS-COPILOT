from app.models.transaction import Transaction
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.product import Product
from app.models.restock import Restock
from app.schemas.restock import RestockCreate, RestockResponse

router = APIRouter(prefix="/restocks", tags=["Restocks"])


@router.post("/", response_model=RestockResponse)
def create_restock(data: RestockCreate, db: Session = Depends(get_db)):
    product = db.get(Product, data.product_id)

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    restock = Restock(
        product_id=data.product_id,
        quantity=data.quantity,
        unit_cost=data.unit_cost
    )

    try:
        product.stock_quantity += data.quantity
        db.add(restock)
        db.flush()

        db.add(Transaction(
            transaction_type="RESTOCK",
            reference_id=restock.id,
            amount=data.unit_cost * data.quantity,
            description=f"Restocked {data.quantity} units of {product.name}"
        ))

        db.commit()
        db.refresh(restock)
        return restock
    except Exception:
        db.rollback()
        raise


@router.get("/", response_model=list[RestockResponse])
def get_restocks(db: Session = Depends(get_db)):
    return db.query(Restock).order_by(Restock.id.desc()).all()
