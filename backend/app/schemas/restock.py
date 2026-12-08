
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class RestockCreate(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)
    unit_cost: Decimal = Field(gt=0, max_digits=10, decimal_places=2)


class RestockResponse(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_cost: Decimal

    model_config = ConfigDict(from_attributes=True)
