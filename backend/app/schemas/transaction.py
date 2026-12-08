
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class TransactionResponse(BaseModel):
    id: int
    transaction_type: str
    reference_id: int
    amount: Decimal
    description: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
