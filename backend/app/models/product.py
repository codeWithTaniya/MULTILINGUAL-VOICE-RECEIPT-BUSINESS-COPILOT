
from sqlalchemy import String, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column
from decimal import Decimal

from app.database.connection import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    sku: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )

  

    selling_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )

    stock_quantity: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    unit: Mapped[str] = mapped_column(
        String(20), default="piece", nullable=False
    )
