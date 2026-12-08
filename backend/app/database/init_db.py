from app.models.restock import Restock
from app.models.payment import Payment
from app.models.sale_item import SaleItem
from app.database.connection import Base, engine
from app.models.customer import Customer
from app.models.transaction import Transaction


# Import models so SQLAlchemy knows which tables to create.
from app.models.sale import Sale
from app.models.product import Product


def init_db():
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    init_db()
    print("Database tables created successfully!")
