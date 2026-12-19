from decimal import Decimal
from pathlib import Path
import sys
import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
for path in (str(ROOT_DIR), str(BACKEND_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from ai.nodes import execution
from app.database.connection import Base, get_db
from app.database import init_db as _init_db  # registers all model classes
from app.main import app
from app.models.payment import Payment
from app.models.product import Product
from app.models.restock import Restock
from app.models.sale import Sale
from app.models.sale_item import SaleItem
from app.models.transaction import Transaction


class CopilotApprovalAPITests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.TestSession = sessionmaker(
            bind=self.engine, autoflush=False, autocommit=False
        )
        self.original_session_local = execution.SessionLocal
        self.original_dependency_overrides = app.dependency_overrides.copy()
        execution.SessionLocal = self.TestSession

        def override_get_db():
            db = self.TestSession()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)

        with self.TestSession() as db:
            self.product = Product(
                name="Parle-G", sku="TEST-PARLE-G",
                selling_price=Decimal("10.00"), stock_quantity=20,
                unit="packet",
            )
            db.add(self.product)
            db.commit()
            db.refresh(self.product)
            self.product_id = self.product.id

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.original_dependency_overrides)
        execution.SessionLocal = self.original_session_local
        self.engine.dispose()

    def start_and_approve(self, raw_input, extracted_data):
        pending = self.client.post("/copilot/run", json={
            "raw_input": raw_input,
            "input_type": "text",
            "extracted_data": extracted_data,
        })
        self.assertEqual(pending.status_code, 200, pending.text)
        pending_body = pending.json()
        self.assertEqual(pending_body["status"], "PENDING_APPROVAL")
        self.assertTrue(pending_body["requires_approval"])

        completed = self.client.post("/copilot/approve", json={
            "thread_id": pending_body["thread_id"],
            "approved": True,
        })
        self.assertEqual(completed.status_code, 200, completed.text)
        self.assertEqual(completed.json()["status"], "COMPLETED")
        return completed.json()

    def test_approved_sale_updates_stock_and_records(self):
        result = self.start_and_approve(
            "Sell 2 Parle-G packets",
            {"product_id": self.product_id, "quantity": 2},
        )
        sale_id = result["execution_result"]["sale_id"]

        with self.TestSession() as db:
            self.assertEqual(db.get(Product, self.product_id).stock_quantity, 18)
            sale = db.get(Sale, sale_id)
            self.assertEqual(sale.total_amount, Decimal("20.00"))
            item = db.query(SaleItem).filter_by(sale_id=sale_id).one()
            self.assertEqual(item.quantity, 2)
            transaction = db.query(Transaction).filter_by(
                transaction_type="SALE", reference_id=sale_id
            ).one()
            self.assertEqual(transaction.amount, Decimal("20.00"))

    def test_approved_restock_updates_stock_and_records(self):
        result = self.start_and_approve(
            "Restock Parle-G",
            {"product_id": self.product_id, "quantity": 5, "unit_cost": 7},
        )
        restock_id = result["execution_result"]["restock_id"]

        with self.TestSession() as db:
            self.assertEqual(db.get(Product, self.product_id).stock_quantity, 25)
            restock = db.get(Restock, restock_id)
            self.assertEqual(restock.quantity, 5)
            transaction = db.query(Transaction).filter_by(
                transaction_type="RESTOCK", reference_id=restock_id
            ).one()
            self.assertEqual(transaction.amount, Decimal("35.00"))

    def test_approved_payment_records_payment_and_transaction(self):
        with self.TestSession() as db:
            sale = Sale(total_amount=Decimal("100.00"))
            db.add(sale)
            db.commit()
            db.refresh(sale)
            sale_id = sale.id

        result = self.start_and_approve(
            "Customer paid 25 rupees",
            {"sale_id": sale_id, "amount": 25},
        )
        payment_id = result["execution_result"]["payment_id"]

        with self.TestSession() as db:
            payment = db.get(Payment, payment_id)
            self.assertEqual(payment.amount, Decimal("25.00"))
            transaction = db.query(Transaction).filter_by(
                transaction_type="PAYMENT", reference_id=payment_id
            ).one()
            self.assertEqual(transaction.amount, Decimal("25.00"))
            self.assertEqual(
                result["execution_result"]["remaining_balance"], "75.00"
            )

    def test_missing_restock_unit_cost_is_blocked_before_approval(self):
        response = self.client.post("/copilot/run", json={
            "raw_input": "Restock Parle-G",
            "input_type": "text",
            "extracted_data": {"product_id": self.product_id, "quantity": 5},
        })

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["status"], "VALIDATION_FAILED")
        self.assertFalse(body["requires_approval"])
        self.assertIn("Unit cost is missing.", body["validation_errors"])

    def test_unknown_intent_is_reported_and_not_approved(self):
        response = self.client.post("/copilot/run", json={
            "raw_input": "Tell me a joke",
            "input_type": "text",
            "extracted_data": {},
        })

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["intent"], "UNKNOWN")
        self.assertEqual(body["status"], "VALIDATION_FAILED")
        self.assertFalse(body["requires_approval"])
        self.assertIn(
            "Could not identify the business operation.",
            body["validation_errors"],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
