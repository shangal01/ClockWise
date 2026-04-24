from datetime import datetime
from app import db


class Appointment(db.Model):
    __tablename__ = 'Appointment'

    apptID    = db.Column(db.Integer,  primary_key=True, autoincrement=True)
    clientID  = db.Column(db.Integer,  db.ForeignKey('Client.clientID'),          nullable=False)
    serviceID = db.Column(db.Integer,  db.ForeignKey('Service.serviceID'),         nullable=False)
    staffID   = db.Column(db.Integer,  db.ForeignKey('BusinessUser.employeeID'),   nullable=False)
    startTime = db.Column(db.DateTime, nullable=False)
    endTime   = db.Column(db.DateTime, nullable=False)
    status    = db.Column(db.String(20), nullable=False, default='confirmed')

    # Relationships
    service       = db.relationship('Service',      foreign_keys=[serviceID], lazy=True)
    staff         = db.relationship('BusinessUser', foreign_keys=[staffID],   lazy=True)
    notifications = db.relationship('Notification', backref='appointment',    lazy=True)

    def __init__(self, clientID: int, serviceID: int, staffID: int,
                 startTime: datetime, endTime: datetime, appt_status: str):
        self.clientID  = clientID
        self.serviceID = serviceID
        self.staffID   = staffID
        self.startTime = startTime
        self.endTime   = endTime
        self.status    = appt_status

    # Setters
    @property
    def status_val(self):
        return self.status

    @status_val.setter
    def status_val(self, value: str):
        allowed = ['confirmed', 'cancelled', 'modified', 'completed']
        if value in allowed:
            self.status = value
        else:
            raise ValueError(f'Status must be one of {allowed}')

    #Methods
    def create(self):
        """
        Saves this appointment to the database after a final conflict check.
        Triggers a confirmation notification to the client.
        """
        existing = Appointment.query.filter(
            Appointment.staffID != self.staffID,
            Appointment.status  != 'cancelled'
        ).all()
        for appt in existing:
            if appt.check_conflict(self.startTime, self.endTime):
                raise ValueError('This time slot conflicts with an existing appointment')

        db.session.add(self)
        db.session.commit()

        self._send_notification('confirmation')

    def cancel(self):
        """
        Sets status to cancelled and triggers a cancellation notification.
        """
        if self.status == 'cancelled':
            raise ValueError('Appointment is already cancelled')
        self.status = 'cancelled'
        db.session.commit()
        self._send_notification('cancellation')

    def modify(self, new_start: datetime, new_end: datetime):
        """
        Updates start/end time after checking for conflicts.
        Triggers a confirmation notification for the new time.
        """
        if self.status == 'cancelled':
            raise ValueError('Cannot modify a cancelled appointment')
        if not isinstance(new_start, datetime) or not isinstance(new_end, datetime):
            raise ValueError('Times must be datetime objects')
        if new_end <= new_start:
            raise ValueError('End time must be after start time')

        others = Appointment.query.filter(
            Appointment.staffID == self.staffID,
            Appointment.status  != 'cancelled',
            Appointment.apptID  != self.apptID
        ).all()
        for other in others:
            if other.check_conflict(new_start, new_end):
                raise ValueError('New time conflicts with an existing appointment')

        self.startTime = new_start
        self.endTime   = new_end
        self.status    = 'modified'
        db.session.commit()
        self._send_notification('confirmation')

    def check_conflict(self, new_start: datetime, new_end: datetime) -> bool:
        """
        Returns True if the given range overlaps with this appointment.
        """
        return self.startTime < new_end and self.endTime > new_start

    def _send_notification(self, notif_type: str):
        """
        creates and sends a Notification for this appointment.
        Silently passes if email sending fails so booking is never blocked.
        """
        from app.models.notification import Notification
        try:
            notif = Notification(
                apptID       = self.apptID,
                clientID     = self.clientID,
                notif_type   = notif_type,
                sentAt       = datetime.now(),
                comm_channel = 'email'
            )
            notif.send()
        except Exception:
            pass   # Notification failure should never block the booking
