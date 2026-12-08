
from sqlalchemy.orm import Session
from app.models.product import Product


def get_inventory_service(db: Session):
    products = db.query(Product).order_by(Product.name).all()

    return {
        "success": True,
        "products": [
            {
                "product_id": product.id,
                "name": product.name,
                "stock_quantity": product.stock_quantity,
                "unit": product.unit,
                "selling_price": str(product.selling_price)
            }
            for product in products
        ]
    }
