
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import input_processing.extraction.id_resolver  # noqa: F401
from app.database.connection import Base
from app.models.product import Product
from app.services.sales_service import create_sale_service


@pytest.fixture()
def isolated_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()

    db.add(
        Product(
            id=1,
            name="Rice",
            sku="RICE-01",
            selling_price=Decimal("60.00"),
            stock_quantity=50,
            unit="kg",
        )
    )
    db.commit()

    try:
        yield db
    finally:
        db.close()
        engine.dispose()


def test_valid_sale_decreases_stock(isolated_db):
    result = create_sale_service(
        isolated_db,
        customer_id=None,
        items=[{"product_id": 1, "quantity": 2}],
    )

    product = isolated_db.get(Product, 1)

    assert result["success"] is True
    assert result["total_amount"] == Decimal("120.00")
    assert product.stock_quantity == 48


@pytest.mark.parametrize("quantity", [0.5, Decimal("0.5"), True])
def test_invalid_fractional_or_boolean_quantity_rejected(
    isolated_db, quantity
):
    with pytest.raises(ValueError):
        create_sale_service(
            isolated_db,
            customer_id=None,
            items=[{"product_id": 1, "quantity": quantity}],
        )

    assert isolated_db.get(Product, 1).stock_quantity == 50


@pytest.mark.parametrize("quantity", [0, -1])
def test_nonpositive_quantity_rejected(isolated_db, quantity):
    with pytest.raises(ValueError):
        create_sale_service(
            isolated_db,
            customer_id=None,
            items=[{"product_id": 1, "quantity": quantity}],
        )

    assert isolated_db.get(Product, 1).stock_quantity == 50
