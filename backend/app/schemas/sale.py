
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from app.schemas.sale_item import SaleItemCreate, SaleItemResponse


class SaleCreate(BaseModel):
    customer_id: int | None = Field(default=None, gt=0)
    items: list[SaleItemCreate] = Field(min_length=1)

    @model_validator(mode="after")
    def prevent_duplicate_products(self):
        product_ids = [item.product_id for item in self.items]

        if len(product_ids) != len(set(product_ids)):
            raise ValueError("A product can appear only once per sale")

        return self


class SaleResponse(BaseModel):
    id: int
    customer_id: int | None
    total_amount: Decimal
    items: list[SaleItemResponse]
