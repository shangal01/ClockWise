"""
sends 24-hour appointment reminder emails.

Setup:
    pip install APScheduler

The scheduler is started automatically when run.py starts the app.
"""

from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler


def send_due_reminders(app):
    """
    This function is called every 15 minutes by APScheduler.
    """
    with app.app_context():
        from app import db
        from app.models.notification import Notification
        from app.models.client       import Client
        from app.models.appointment  import Appointment

        now = datetime.now()

        # Find all unsent reminders whose scheduled time has passed.

        due_reminders = Notification.query.filter(
            Notification.notifType == 'reminder',
            Notification.sentAt    <= now
        ).all()

        sent_count = 0
        for notif in due_reminders:
            try:
                # Re-send using the existing send() method 
                notif.send()
                sent_count += 1
            except Exception as e:
                # Log the error but keep going so one bad record
                # doesn't stop the rest from being sent
                print(f'[Scheduler] Failed to send reminder notifID='
                      f'{notif.notifID}: {e}')

        if sent_count > 0:
            print(f'[Scheduler] Sent {sent_count} reminder(s) at {now:%Y-%m-%d %H:%M}')


def start_scheduler(app):
    """
    Creates and starts the APScheduler background scheduler.
    Registers send_due_reminders to run every 15 minutes.
    """
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        func     = send_due_reminders,
        args     = [app],
        trigger  = 'interval',
        minutes  = 15,
        id       = 'reminder_job',
        name     = 'Send due appointment reminders',
        replace_existing = True
    )
    scheduler.start()
    print('[Scheduler] Started — checking for reminders every 15 minutes.')
    return scheduler
