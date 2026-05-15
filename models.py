from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from datetime import datetime

DATABASE_URL = "sqlite:///./b2b_app.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    tally_name = Column(String, unique=True, index=True)
    phone_number = Column(String, index=True)
    outstanding_balance = Column(Float, default=0.0)

    orders = relationship("Order", back_populates="customer")
    payments = relationship("Payment", back_populates="customer")

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    total_amount = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)
    due_date = Column(DateTime)
    synced_to_tally = Column(Boolean, default=False)
    status = Column(String, default="PENDING") # PENDING, DELIVERED, PAID
    last_reminder_sent_date = Column(DateTime, nullable=True)

    customer = relationship("Customer", back_populates="orders")

class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    amount = Column(Float)
    mode = Column(String) # Cash, Cheque, etc.
    created_at = Column(DateTime, default=datetime.utcnow)
    synced_to_tally = Column(Boolean, default=False)

    customer = relationship("Customer", back_populates="payments")

# Create tables
Base.metadata.create_all(bind=engine)
