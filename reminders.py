from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from models import SessionLocal, Order, Customer
import time

def send_message(customer_name: str, phone: str, message: str):
    """Mock function to simulate sending SMS/WhatsApp."""
    print(f"\n[MESSAGING SERVICE] Sending to {customer_name} ({phone}):")
    print(f"Message: {message}\n")

def check_and_send_reminders():
    """Checks outstanding orders and sends reminders based on the 30-day credit cycle."""
    db: Session = SessionLocal()
    try:
        # Get all pending orders
        pending_orders = db.query(Order).filter(Order.status == "PENDING").all()
        now = datetime.utcnow()

        for order in pending_orders:
            if not order.due_date:
                continue

            customer = order.customer
            if not customer.phone_number:
                # No phone number to send to
                continue

            # Prevent sending multiple reminders on the same day
            if order.last_reminder_sent_date and order.last_reminder_sent_date.date() == now.date():
                continue

            days_until_due = (order.due_date.date() - now.date()).days
            reminder_sent = False

            # 5 days before
            if days_until_due == 5:
                send_message(customer.tally_name, customer.phone_number,
                             f"Reminder: Your payment of Rs. {order.total_amount} is due in 5 days.")
                reminder_sent = True
            # 2 days before
            elif days_until_due == 2:
                send_message(customer.tally_name, customer.phone_number,
                             f"Urgent Reminder: Your payment of Rs. {order.total_amount} is due in 2 days.")
                reminder_sent = True
            # On the day
            elif days_until_due == 0:
                send_message(customer.tally_name, customer.phone_number,
                             f"Due Today: Your payment of Rs. {order.total_amount} is due today.")
                reminder_sent = True
            # Daily after due date
            elif days_until_due < 0:
                send_message(customer.tally_name, customer.phone_number,
                             f"Overdue: Your payment of Rs. {order.total_amount} was due {-days_until_due} days ago. Please pay immediately.")
                reminder_sent = True

            if reminder_sent:
                order.last_reminder_sent_date = now
                db.commit()

    finally:
        db.close()

def start_scheduler():
    scheduler = BackgroundScheduler()
    # Run once a day at 9 AM
    scheduler.add_job(check_and_send_reminders, 'cron', hour=9)
    scheduler.start()
    print("Reminder scheduler started.")

if __name__ == "__main__":
    start_scheduler()
    try:
        # Keep the main thread alive
        while True:
            time.sleep(2)
    except (KeyboardInterrupt, SystemExit):
        pass
