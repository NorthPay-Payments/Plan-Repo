"""NorthPay Sandbox API (stand-in). Deliberately flawed: see README."""
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.store import PAYMENTS

app = FastAPI(title="NorthPay Sandbox API")


class PaymentCreate(BaseModel):
    merchant_id: str
    amount: float  # GAP: money as float
    currency: str = "USD"
    card_token: str  # synthetic token, never a real card number


class CaptureRequest(BaseModel):
    amount: float | None = None  # GAP: float


@app.post("/payments", status_code=201)
def create_payment(body: PaymentCreate):
    # GAP: no idempotency key, so a retried request creates a duplicate payment
    payment_id = f"pay_{uuid.uuid4().hex[:12]}"
    PAYMENTS[payment_id] = {
        "id": payment_id,
        "merchant_id": body.merchant_id,
        "amount": body.amount,
        "currency": body.currency,
        "status": "authorized",
        "captured_amount": 0.0,
    }
    return PAYMENTS[payment_id]


@app.get("/payments/{payment_id}")
def get_payment(payment_id: str):
    if payment_id not in PAYMENTS:
        raise HTTPException(status_code=404, detail="payment not found")
    return PAYMENTS[payment_id]


@app.post("/payments/{payment_id}/capture")
def capture_payment(payment_id: str, body: CaptureRequest):
    payment = PAYMENTS.get(payment_id)
    if payment is None:
        raise HTTPException(status_code=404, detail="payment not found")
    if payment["status"] != "authorized":
        raise HTTPException(status_code=409, detail="payment not capturable")
    amount = body.amount if body.amount is not None else payment["amount"]
    if amount > payment["amount"]:
        raise HTTPException(status_code=422, detail="capture exceeds authorized amount")
    payment["captured_amount"] = amount  # GAP: float arithmetic
    payment["status"] = "captured"
    # GAP: no audit log entry
    return payment
