# B2B Marketplace Backend

This is a local Python-based backend for a B2B marketplace application designed for salespersons. It provides a secure, locally-hosted FastAPI server that integrates directly with a local Tally server (running on port 9000). By keeping the integration local, no external tunnels (like Ngrok) are required, ensuring your financial data remains safe on your own network.

## Features

- **Tally Integration:** Syncs customer data (including outstanding balances) from Tally. Pushes Sales Vouchers and Receipt Vouchers directly to Tally.
- **Automated Tax Calculation:** Automatically calculates CGST (9%), SGST (9%), and applies round-offs when placing an order.
- **Payment & Order Tracking:** Logs payments and updates customer outstanding balances locally. Tracks order payment status (PENDING/PAID).
- **Automated Reminders:** A reminder script (`reminders.py`) that monitors the 30-day credit period. It sends automated reminders (mocked output) at specific intervals: 5 days before due date, 2 days before, on the due date, and daily if overdue. It is designed to be run daily via Windows Task Scheduler.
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

### 2. Configure Windows Task Scheduler for Reminders
The `reminders.py` script checks pending orders and sends messages once per run. To automate this daily:
1. Open **Task Scheduler** in Windows.
2. Click **Create Basic Task** and name it "B2B Payment Reminders".
3. Set the trigger to **Daily** and choose a time (e.g., 9:00 AM).
4. For the Action, choose **Start a program**.
5. In the **Program/script** field, browse and select your `python.exe` (from your virtual environment if you created one).
6. In the **Add arguments** field, type `reminders.py`.
7. In the **Start in** field, paste the full path to your project folder.
8. Finish and save the task.

## Running Tests

To verify that the tax logic, XML generation, and endpoints are working correctly, run the provided test suite using pytest:
```bash
pytest test_app.py
```
