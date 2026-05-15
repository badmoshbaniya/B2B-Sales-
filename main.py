from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta

from models import SessionLocal, Customer, Order, Payment
import tally_api

app = FastAPI(title="B2B Marketplace API")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Pydantic Schemas
class ItemSchema(BaseModel):
    name: str
    rate: float
    qty: float
    tax_rate: float = 18.0

class OrderCreate(BaseModel):
    customer_name: str
    items: List[ItemSchema]

class PaymentCreate(BaseModel):
    customer_name: str
    amount: float
    mode: str = "Cash"

class LogisticsBook(BaseModel):
    order_id: int
    provider: str # rapido or porter
    store_address: str
    destination_address: str

@app.get("/customers/sync")
async def sync_customers_from_tally(db: Session = Depends(get_db)):
    """Fetch customers from Tally and store in local DB."""
    xml_req = tally_api.fetch_customers_xml()
    tally_resp = await tally_api.send_to_tally(xml_req)
    if not tally_resp:
        raise HTTPException(status_code=502, detail="Could not reach Tally Server")

    customers_data = tally_api.parse_customers_response(tally_resp)
    added_count = 0
    for c_data in customers_data:
        existing = db.query(Customer).filter(Customer.tally_name == c_data['name']).first()
        if not existing:
            new_cust = Customer(tally_name=c_data['name'], outstanding_balance=c_data.get('balance', 0.0))
            db.add(new_cust)
            added_count += 1
        else:
            existing.outstanding_balance = c_data.get('balance', 0.0)
    db.commit()
    return {"message": f"Synced {added_count} new customers from Tally", "total_received": len(customers_data)}

@app.get("/customers")
def get_customers(db: Session = Depends(get_db)):
    return db.query(Customer).all()

@app.post("/orders")
async def place_order(order: OrderCreate, db: Session = Depends(get_db)):
    """Place an order, calculate taxes, save locally, and push to Tally."""
    customer = db.query(Customer).filter(Customer.tally_name == order.customer_name).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    items_dict = [item.dict() for item in order.items]
    total_base = sum(item['rate'] * item['qty'] for item in items_dict)
    tax_info = tally_api.calculate_taxes_and_roundoff(total_base)

    # Save locally
    new_order = Order(
        customer_id=customer.id,
        total_amount=tax_info['total'],
        due_date=datetime.utcnow() + timedelta(days=30)
    )
    db.add(new_order)

    # Update outstanding locally
    customer.outstanding_balance += tax_info['total']
    db.commit()
    db.refresh(new_order)

    # Push to Tally
    date_str = datetime.now().strftime("%Y%m%d")
    sales_xml = tally_api.push_sales_voucher_xml(order.customer_name, date_str, items_dict)
    tally_resp = await tally_api.send_to_tally(sales_xml)

    if "<CREATED>1</CREATED>" in tally_resp:
        new_order.synced_to_tally = True
        db.commit()

    return {"message": "Order placed successfully", "order_id": new_order.id, "tax_info": tax_info, "tally_synced": new_order.synced_to_tally}

@app.post("/payments")
async def log_payment(payment: PaymentCreate, db: Session = Depends(get_db)):
    """Log a payment, update balance, and push to Tally."""
    customer = db.query(Customer).filter(Customer.tally_name == payment.customer_name).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    # Save locally
    new_payment = Payment(
        customer_id=customer.id,
        amount=payment.amount,
        mode=payment.mode
    )
    db.add(new_payment)

    # Deduct from outstanding
    customer.outstanding_balance -= payment.amount

    # Settle pending orders (simple FIFO logic)
    pending_orders = db.query(Order).filter(
        Order.customer_id == customer.id,
        Order.status == "PENDING"
    ).order_by(Order.created_at.asc()).all()

    remaining_payment = payment.amount
    for order in pending_orders:
        if remaining_payment >= order.total_amount:
            remaining_payment -= order.total_amount
            order.status = "PAID"
        else:
            # Partially paid, but for reminders sake, we'll keep it simple
            # In a full system, you'd track `amount_paid` per order.
            break

    db.commit()
    db.refresh(new_payment)

    # Push to Tally
    date_str = datetime.now().strftime("%Y%m%d")
    receipt_xml = tally_api.push_receipt_voucher_xml(payment.customer_name, date_str, payment.amount, payment.mode)
    tally_resp = await tally_api.send_to_tally(receipt_xml)

    if "<CREATED>1</CREATED>" in tally_resp:
        new_payment.synced_to_tally = True
        db.commit()

    return {"message": "Payment logged successfully", "new_balance": customer.outstanding_balance, "tally_synced": new_payment.synced_to_tally}

@app.post("/logistics/book")
def book_logistics(booking: LogisticsBook):
    """Mock endpoint to simulate booking Rapido/Porter directly from the order."""
    # In reality, this would integrate with Porter or Rapido APIs
    return {
        "message": f"Successfully booked {booking.provider} for Order #{booking.order_id}",
        "tracking_url": f"https://track.{booking.provider}.com/demo-12345",
        "estimated_cost": 150.0
    }
