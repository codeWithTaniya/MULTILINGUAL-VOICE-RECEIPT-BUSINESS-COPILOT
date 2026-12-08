
from pydantic import BaseModel, ConfigDict, Field


class CustomerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    phone: str | None = Field(default=None, max_length=15)


class CustomerResponse(BaseModel):
    id: int
    name: str
    phone: str | None

    model_config = ConfigDict(from_attributes=True)
