from fastapi import FastAPI

from app.api.copilot import router as copilot_router
from app.api.customers import router as customers_router
from app.api.payments import router as payments_router
from app.api.products import router as products_router
from app.api.receipts import router as receipts_router
from app.api.restocks import router as restocks_router
from app.api.sales import router as sales_router
from app.api.transactions import router as transactions_router
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG
)

app.include_router(transactions_router)
app.include_router(restocks_router)
app.include_router(payments_router)
app.include_router(sales_router)
app.include_router(products_router)
app.include_router(customers_router)
app.include_router(copilot_router)
app.include_router(receipts_router)


@app.get("/")
def home():
    return {
        "message": "Business Copilot API is running!"
    }
