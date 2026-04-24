from datetime import datetime
from app import db
from app.models.user import User


class Client(User):
    __tablename__ = 'Client'

    clientID = db.Column(db.Integer, db.ForeignKey('User.userID'), primary_key=True)
    phone    = db.Column(db.String(20))
    commPref = db.Column(db.String(50), default='email')
    notes    = db.Column(db.Text)

    __mapper_args__ = {'polymorphic_identity': 'client'}


    appointments = db.relationship('Appointment', backref='client',    lazy=True,
                                   foreign_keys='Appointment.clientID')
    preferences  = db.relationship('CustomerPreference', backref='client',
                                   uselist=False, lazy=True)

    def __init__(self, email: str, password: str,
                 phone: str, commPref: str, notes: str = ''):
        super().__init__(email, password, role='client')
        self.clientID = None   # set by DB autoincrement via userID FK
        self.phone    = phone
        self.commPref = commPref
        self.notes    = notes

    # getters
    @property
    def phone_val(self):
        return self.phone

    @property
    def commPref_val(self):
        return self.commPref

    # setters
    @phone_val.setter
    def phone_val(self, value: str):
        digits = value.replace('-', '').replace(' ', '').replace('(', '').replace(')', '')
        if digits.isdigit() and len(digits) >= 7:
            self.phone = value
        else:
            raise ValueError('Invalid phone number')

    @commPref_val.setter
    def commPref_val(self, value: str):
        allowed = ['email', 'sms', 'none']
        if value in allowed:
            self.commPref = value
        else:
            raise ValueError(f'Communication preference must be one of {allowed}')

    # methods
    def book_appointment(self, service_id: int, staff_id: int,
                         start_time: datetime, end_time: datetime):
        """
        Books a new appointment.
        Checks availability and conflicts before saving.
        Returns the new Appointment object.
        """
        from app.models.appointment  import Appointment
        from app.models.availability import Availability

        slot = Availability.query.filter(
            Availability.date      == start_time.date(),
            Availability.startTime <= start_time.time(),
            Availability.endTime   >= end_time.time(),
            Availability.isBlocked == False
        ).first()
        if slot is None:
            raise ValueError('The selected time slot is not available or outside business hours')

        existing = Appointment.query.filter_by(staffID=staff_id).all()
        for appt in existing:
            if appt.status != 'cancelled' and appt.check_conflict(start_time, end_time):
                raise ValueError('That time slot is already booked')

        new_appt = Appointment(
            clientID    = self.clientID,
            serviceID   = service_id,
            staffID     = staff_id,
            startTime   = start_time,
            endTime     = end_time,
            appt_status = 'confirmed'
        )
        db.session.add(new_appt)
        db.session.commit()
        return new_appt

    def cancel_appointment(self, appt_id: int):
        """
        Cancels an appointment belonging to this client.
        """
        from app.models.appointment import Appointment
        appt = Appointment.query.get(appt_id)
        if appt is None or appt.clientID != self.clientID:
            raise ValueError('Appointment not found for this client')
        if appt.status == 'cancelled':
            raise ValueError('Appointment is already cancelled')
        appt.status = 'cancelled'
        db.session.commit()

    def modify_appointment(self, appt_id: int,
                           new_start: datetime, new_end: datetime):
        """
        Modifies the date/time of an appointment belonging to this client.
        Checks conflicts before saving.
        """
        from app.models.appointment import Appointment
        appt = Appointment.query.get(appt_id)
        if appt is None or appt.clientID != self.clientID:
            raise ValueError('Appointment not found for this client')
        if appt.status == 'cancelled':
            raise ValueError('Cannot modify a cancelled appointment')

        others = Appointment.query.filter(
            Appointment.apptID  != appt_id,
            Appointment.staffID == appt.staffID,
            Appointment.status  != 'cancelled'
        ).all()
        for other in others:
            if other.check_conflict(new_start, new_end):
                raise ValueError('The new time conflicts with an existing booking')

        appt.startTime = new_start
        appt.endTime   = new_end
        appt.status    = 'modified'
        db.session.commit()

    def view_history(self) -> list:
        """Returns all appointments for this client, newest first."""
        from app.models.appointment import Appointment
        return Appointment.query.filter_by(
            clientID=self.clientID
        ).order_by(Appointment.startTime.desc()).all()
