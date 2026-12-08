
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict


class PaymentCreate(BaseModel):
    sale_id: int = Field(gt=0)
    amount: Decimal = Field(
        gt=0, max_digits=10, decimal_places=2
    )
    payment_method: str = Field(
        min_length=1, max_length=30
    )


class PaymentResponse(BaseModel):
    id: int
    sale_id: int
    amount: Decimal
    payment_method: str

    model_config = ConfigDict(from_attributes=True)
