
import uuid
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from langgraph.types import Command

import ai.nodes.execution as execution

from app.database.connection import Base
from app.models.product import Product
from ai.graph.business_graph import business_graph


@pytest.fixture
def test_db(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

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
    db.close()

    # Redirect graph execution to the temporary database.
    monkeypatch.setattr(execution, "SessionLocal", TestingSessionLocal)

    yield TestingSessionLocal

    engine.dispose()


def test_hinglish_sale_uses_canonical_intent():
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    result = business_graph.invoke(
        {
            "raw_input": "Rahul ko 2 kg rice de do",
            "input_type": "text",
            "extracted_data": {
                "intent": "SALE",
                "product_id": 1,
                "quantity": 2,
                "customer_id": 1,
            },
        },
        config=config,
    )

    assert result["intent"] == "SALE"
    assert "__interrupt__" in result
    assert result["__interrupt__"][0].value["intent"] == "SALE"


def test_hinglish_query_executes_without_approval(test_db):
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    result = business_graph.invoke(
        {
            "raw_input": "Kitna rice stock bacha hai?",
            "input_type": "text",
            "extracted_data": {
                "intent": "QUERY",
                "query_text": "Kitna rice stock bacha hai?",
            },
        },
        config=config,
    )

    assert result["intent"] == "QUERY"
    assert "__interrupt__" not in result
    assert result["status"] == "COMPLETED"

    products = result["execution_result"]["products"]
    assert len(products) == 1
    assert products[0]["name"] == "Rice"
    assert products[0]["stock_quantity"] == 50

    assert "Rice" in result["response"]
    assert "50 kg" in result["response"]


def test_rejected_sale_does_not_change_stock(test_db):
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    result = business_graph.invoke(
        {
            "raw_input": "Rahul ko 2 kg rice de do",
            "input_type": "text",
            "extracted_data": {
                "intent": "SALE",
                "product_id": 1,
                "quantity": 2,
            },
        },
        config=config,
    )

    assert "__interrupt__" in result

    result = business_graph.invoke(
        Command(resume=False),
        config=config,
    )

    assert result["status"] == "REJECTED"
    assert "execution_result" not in result

    db = test_db()
    try:
        product = db.query(Product).filter_by(id=1).one()
        assert product.stock_quantity == 50
    finally:
        db.close()
