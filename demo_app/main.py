"""HTTP layer: request validation, routes and static pages."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, Header, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator

from demo_app import db, service

STATIC = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.initialize()
    yield


app = FastAPI(title="Demo orders API", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class OrderLine(StrictModel):
    sku: str
    quantity: int = Field(ge=1, le=100)


class NewOrder(StrictModel):
    customer_name: str = Field(min_length=1, max_length=80)
    items: List[OrderLine] = Field(min_length=1)

    @field_validator("items")
    @classmethod
    def skus_are_unique(cls, items: List[OrderLine]) -> List[OrderLine]:
        if len({item.sku for item in items}) != len(items):
            raise ValueError("each product may appear only once")
        return items


class Payment(StrictModel):
    card_token: str = Field(min_length=1)


class Refund(StrictModel):
    amount_cents: int = Field(gt=0)


@app.exception_handler(service.DomainError)
async def handle_domain_error(_: Request, error: service.DomainError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status, content={"code": error.code, "message": error.message}
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/products")
def products():
    return service.list_products()


@app.post("/api/orders", status_code=201)
def create_order(order: NewOrder):
    return service.create_order(
        order.customer_name, {item.sku: item.quantity for item in order.items}
    )


@app.get("/api/orders/{order_id}")
def get_order(order_id: int):
    return service.get_order(order_id)


@app.post("/api/orders/{order_id}/cancel")
def cancel_order(order_id: int):
    return service.cancel_order(order_id)


@app.post("/api/orders/{order_id}/payments")
def pay_order(order_id: int, payment: Payment, idempotency_key: Optional[str] = Header(None)):
    return service.pay_order(order_id, payment.card_token, idempotency_key)


@app.post("/api/orders/{order_id}/refunds")
def refund_order(order_id: int, refund: Refund):
    return service.refund_order(order_id, refund.amount_cents)


@app.get("/api/reports/daily-sales")
def daily_sales():
    return service.get_daily_sales()


@app.post("/api/reports/daily-sales/refresh")
def refresh_daily_sales():
    return service.refresh_daily_sales()


@app.get("/", include_in_schema=False)
def catalog_page():
    return FileResponse(STATIC / "catalog.html")


@app.get("/orders/{order_id}", include_in_schema=False)
def order_page(order_id: int):
    return FileResponse(STATIC / "order.html")


@app.get("/reports", include_in_schema=False)
def report_page():
    return FileResponse(STATIC / "report.html")
