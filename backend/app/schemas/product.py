
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    sku: str = Field(min_length=1, max_length=50)
    selling_price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    stock_quantity: int = Field(ge=0)
    unit: str = Field(default="piece", max_length=20)


class ProductResponse(BaseModel):
    id: int
    name: str
    sku: str
    selling_price: Decimal
    stock_quantity: int
    unit: str

    model_config = ConfigDict(from_attributes=True)
