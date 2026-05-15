import pytest
from fastapi.testclient import TestClient
from main import app, get_db
from models import Base, engine, SessionLocal, Customer
import tally_api
from datetime import datetime

# Setup test DB
Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

def test_calculate_taxes():
    # Test base amount of 1000 with 18% tax
    tax_info = tally_api.calculate_taxes_and_roundoff(1000.0, 18.0)
    assert tax_info["cgst"] == 90.0
    assert tax_info["sgst"] == 90.0
    assert tax_info["round_off"] == 0.0
    assert tax_info["total"] == 1180.0

    # Test base amount of 1000.5 with 18% tax -> 1180.59 -> rounded to 1181
    tax_info2 = tally_api.calculate_taxes_and_roundoff(1000.5, 18.0)
    assert tax_info2["cgst"] == 90.05
    assert tax_info2["sgst"] == 90.05
    assert tax_info2["total"] == 1181
    assert tax_info2["round_off"] == 0.41

def test_xml_generation():
    items = [{"name": "Item A", "rate": 1000.0, "qty": 1.0, "tax_rate": 18.0}]
    xml = tally_api.push_sales_voucher_xml("Test Customer", "20231010", items)
    assert "<VOUCHERTYPENAME>Sales</VOUCHERTYPENAME>" in xml
    assert "<PARTYLEDGERNAME>Test Customer</PARTYLEDGERNAME>" in xml
    assert "<AMOUNT>90.0</AMOUNT>" in xml # CGST/SGST amounts

def test_xml_receipt_generation():
    xml = tally_api.push_receipt_voucher_xml("Test Customer", "20231010", 5000.0, "Cash")
    assert "<VOUCHERTYPENAME>Receipt</VOUCHERTYPENAME>" in xml
    assert "<LEDGERNAME>Cash</LEDGERNAME>" in xml
    assert "-5000.0" in xml

def test_logistics_booking():
    response = client.post("/logistics/book", json={
        "order_id": 1,
        "provider": "rapido",
        "store_address": "123 Main St",
        "destination_address": "456 Customer Ave"
    })
    assert response.status_code == 200
    assert "Successfully booked rapido" in response.json()["message"]

@pytest.fixture(autouse=True)
def run_around_tests():
    db = SessionLocal()
    # Add a test customer
    if not db.query(Customer).filter(Customer.tally_name == "Test Customer").first():
        db.add(Customer(tally_name="Test Customer", outstanding_balance=0.0))
        db.commit()
    db.close()
    yield

# Mock the tally call to avoid connection error during tests
@pytest.fixture(autouse=True)
def mock_tally_send(monkeypatch):
    async def mock_send(xml_data):
        return "<CREATED>1</CREATED>"
    monkeypatch.setattr(tally_api, "send_to_tally", mock_send)

def test_place_order():
    response = client.post("/orders", json={
        "customer_name": "Test Customer",
        "items": [
            {"name": "Product X", "rate": 1000, "qty": 2, "tax_rate": 18}
        ]
    })
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Order placed successfully"
    assert data["tax_info"]["total"] == 2360

def test_log_payment():
    response = client.post("/payments", json={
        "customer_name": "Test Customer",
        "amount": 1000,
        "mode": "Cheque"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Payment logged successfully"
    assert "new_balance" in data
