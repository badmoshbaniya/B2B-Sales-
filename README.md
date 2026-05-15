# B2B Marketplace Backend

This is a local Python-based backend for a B2B marketplace application designed for salespersons. It provides a secure, locally-hosted FastAPI server that integrates directly with a local Tally server (running on port 9000). By keeping the integration local, no external tunnels (like Ngrok) are required, ensuring your financial data remains safe on your own network.

## Features

- **Tally Integration:** Syncs customer data (including outstanding balances) from Tally. Pushes Sales Vouchers and Receipt Vouchers directly to Tally.
- **Automated Tax Calculation:** Automatically calculates CGST (9%), SGST (9%), and applies round-offs when placing an order.
- **Payment & Order Tracking:** Logs payments and updates customer outstanding balances locally. Tracks order payment status (PENDING/PAID).
- **Automated Reminders:** A background scheduler built with APScheduler that monitors the 30-day credit period. It sends automated reminders (mocked output) at specific intervals: 5 days before due date, 2 days before, on the due date, and daily if overdue.
- **Logistics Integration:** Includes a mock endpoint to book delivery via Rapido or Porter directly from the store to the customer's address.

## Prerequisites

- Python 3.12+
- A running instance of Tally locally on port 9000 with XML export/import enabled.

## Setup Instructions

1. **Clone the repository and enter the directory.**
2. **Create a virtual environment (optional but recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```
3. **Install the dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

### 1. Start the API Server
Run the FastAPI server using Uvicorn:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
You can then access the interactive API documentation (Swagger UI) at:
[http://localhost:8000/docs](http://localhost:8000/docs)

### 2. Start the Reminder Scheduler
In a separate terminal, start the background reminder service:
```bash
python reminders.py
```
This process will run in the background (configured to check daily at 9 AM in production) and send out payment reminders for pending orders based on the 30-day credit cycle.

## Running Tests

To verify that the tax logic, XML generation, and endpoints are working correctly, run the provided test suite using pytest:
```bash
pytest test_app.py
```
