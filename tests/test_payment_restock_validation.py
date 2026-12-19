
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import input_processing.extraction.id_resolver  # noqa: F401
from app.database.connection import Base
from app.models.product import Product
from app.models.sale import Sale
from app.models.payment import Payment
from app.models.restock import Restock
from app.models.transaction import Transaction
from app.services.payment_service import create_payment_service
from app.services.restock_service import create_restock_service


@pytest.fixture()
def isolated_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(bind=engine)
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
    db.add(
        Sale(
            id=1,
            customer_id=None,
            total_amount=Decimal("120.00"),
        )
    )
    db.commit()

    try:
        yield db
    finally:
        db.close()
        engine.dispose()


def test_valid_partial_payment(isolated_db):
    result = create_payment_service(
        isolated_db, 1, Decimal("50.00"), "cash"
    )
    assert result["success"] is True
    assert result["remaining_balance"] == "70.00"
    assert isolated_db.query(Payment).count() == 1
    assert isolated_db.query(Transaction).count() == 1


@pytest.mark.parametrize(
    "amount",
    [Decimal("0"), Decimal("-10"), Decimal("NaN")],
)
def test_invalid_payment_rejected(isolated_db, amount):
    with pytest.raises(ValueError):
        create_payment_service(isolated_db, 1, amount, "cash")

    assert isolated_db.query(Payment).count() == 0
    assert isolated_db.query(Transaction).count() == 0


def test_payment_exceeding_balance_rejected(isolated_db):
    with pytest.raises(ValueError):
        create_payment_service(
            isolated_db, 1, Decimal("150.00"), "cash"
        )

    assert isolated_db.query(Payment).count() == 0
    assert isolated_db.query(Transaction).count() == 0


def test_valid_restock_increases_stock(isolated_db):
    result = create_restock_service(
        isolated_db, 1, 10, Decimal("40.00")
    )
    assert result["success"] is True
    assert result["new_stock"] == 60
    assert result["total_cost"] == "400.00"
    assert isolated_db.query(Restock).count() == 1
    assert isolated_db.query(Transaction).count() == 1


@pytest.mark.parametrize(
    "quantity",
    [0, -1, 0.5, Decimal("0.5"), True],
)
def test_invalid_restock_quantity_rejected(isolated_db, quantity):
    with pytest.raises(ValueError):
        create_restock_service(
            isolated_db, 1, quantity, Decimal("40.00")
        )

    assert isolated_db.get(Product, 1).stock_quantity == 50
    assert isolated_db.query(Restock).count() == 0
    assert isolated_db.query(Transaction).count() == 0


@pytest.mark.parametrize(
    "unit_cost",
    [Decimal("0"), Decimal("-5"), Decimal("NaN")],
)
def test_invalid_restock_cost_rejected(isolated_db, unit_cost):
    with pytest.raises(ValueError):
        create_restock_service(
            isolated_db, 1, 10, unit_cost
        )

    assert isolated_db.get(Product, 1).stock_quantity == 50
    assert isolated_db.query(Restock).count() == 0
    assert isolated_db.query(Transaction).count() == 0
