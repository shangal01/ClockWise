from datetime import datetime, timedelta
from app import db, mail
from flask_mail import Message


class Notification(db.Model):
    __tablename__ = 'Notification'

    notifID   = db.Column(db.Integer,    primary_key=True, autoincrement=True)
    apptID    = db.Column(db.Integer,    db.ForeignKey('Appointment.apptID'), nullable=False)
    clientID  = db.Column(db.Integer,    db.ForeignKey('Client.clientID'),    nullable=False)
    notifType = db.Column(db.String(50), nullable=False)
    sentAt    = db.Column(db.DateTime,   nullable=True)
    channel   = db.Column(db.String(50), nullable=False)

    def __init__(self, apptID: int, clientID: int,
                 notif_type: str, sentAt: datetime, comm_channel: str):
        self.apptID    = apptID
        self.clientID  = clientID
        self.notifType = notif_type
        self.sentAt    = sentAt
        self.channel   = comm_channel

    #setters
    @property
    def notif_type(self):
        return self.notifType

    @notif_type.setter
    def notif_type(self, value: str):
        allowed = ['confirmation', 'cancellation', 'reminder']
        if value in allowed:
            self.notifType = value
        else:
            raise ValueError(f'Notification type must be one of {allowed}')

    # Methods
    def send(self):
        """
        Sends email to the client via Gmail SMTP (Flask-Mail).
        Logs the notification record after sending.
        Raises ValueError if client/appointment not found.
        Raises RuntimeError if sending fails.
        """
        from app.models.client      import Client
        from app.models.appointment import Appointment

        client = Client.query.get(self.clientID)
        if client is None:
            raise ValueError('Client not found — cannot send notification')

        appt = Appointment.query.get(self.apptID)
        if appt is None:
            raise ValueError('Appointment not found — cannot send notification')

        subject, body = self._build_message(appt)

        try:
            msg = Message(subject=subject, recipients=[client.email], body=body)
            mail.send(msg)
            self.sentAt = datetime.now()
            self.log()
        except Exception as e:
            raise RuntimeError(f'Failed to send notification: {str(e)}')

    def schedule(self):
        """
        Schedules a 24-hour reminder by saving a record with the
        scheduled send time. A background job picks this up later.
        Raises ValueError if the appointment is less than 24 hours away.
        """
        from app.models.appointment import Appointment
        appt = Appointment.query.get(self.apptID)
        if appt is None:
            raise ValueError('Appointment not found')

        reminder_time = appt.startTime - timedelta(hours=24)
        if reminder_time <= datetime.now():
            raise ValueError(
                'Appointment is less than 24 hours away — reminder cannot be scheduled'
            )

        self.notifType = 'reminder'
        self.sentAt    = reminder_time
        db.session.add(self)
        db.session.commit()

    def log(self):
        """Persists this notification record to the database."""
        db.session.add(self)
        db.session.commit()

    #Internal helpers
    def _build_message(self, appt) -> tuple:
        """Returns (subject, body) based on notification type."""
        date_str  = appt.startTime.strftime('%B %d, %Y')
        start_str = appt.startTime.strftime('%I:%M %p')
        end_str   = appt.endTime.strftime('%I:%M %p')

        if self.notifType == 'confirmation':
            subject = 'ClockWise — Appointment Confirmed'
            body = (
                f'Hello,\n\n'
                f'Your appointment has been confirmed.\n\n'
                f'Date:  {date_str}\n'
                f'Time:  {start_str} — {end_str}\n\n'
                f'To cancel or reschedule, log in to your account.\n\n'
                f'Thank you,\nClockWise'
            )
        elif self.notifType == 'cancellation':
            subject = 'ClockWise — Appointment Cancelled'
            body = (
                f'Hello,\n\n'
                f'Your appointment on {date_str} at {start_str} has been cancelled.\n\n'
                f'If this was a mistake, please log in to rebook.\n\n'
                f'Thank you,\nClockWise'
            )
        elif self.notifType == 'reminder':
            subject = 'ClockWise — Appointment Reminder'
            body = (
                f'Hello,\n\n'
                f'This is a reminder that you have an appointment tomorrow.\n\n'
                f'Date:  {date_str}\n'
                f'Time:  {start_str} — {end_str}\n\n'
                f'We look forward to seeing you.\n\n'
                f'Thank you,\nClockWise'
            )
        else:
            raise ValueError(f'Unknown notification type: {self.notifType}')

        return subject, body
