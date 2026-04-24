from datetime import datetime
from app import db
from app.models.user import User


class BusinessUser(User):
    __tablename__ = 'BusinessUser'

    employeeID = db.Column(db.Integer, db.ForeignKey('User.userID'), primary_key=True)
    department = db.Column(db.String(100))

    __mapper_args__ = {'polymorphic_identity': 'staff'}

    def __init__(self, email: str, password: str, department: str):
        super().__init__(email, password, role='staff')
        self.department = department

    # ── Getters ───────────────────────────────
    @property
    def department_val(self):
        return self.department

    # ── Setters ───────────────────────────────
    @department_val.setter
    def department_val(self, value: str):
        if value and len(value) > 0:
            self.department = value
        else:
            raise ValueError('Department cannot be empty')

    # ── Methods ───────────────────────────────
    def view_calendar(self, start_date=None, end_date=None) -> list:
        """
        Returns all appointments for this staff member.
        Optionally filtered by date range.
        """
        from app.models.appointment import Appointment
        query = Appointment.query.filter_by(staffID=self.employeeID)
        if start_date:
            query = query.filter(Appointment.startTime >= start_date)
        if end_date:
            query = query.filter(Appointment.endTime   <= end_date)
        return query.order_by(Appointment.startTime.asc()).all()

    def add_appointment(self, client_id: int, service_id: int,
                        start_time: datetime, end_time: datetime):
        """
        Creates an appointment on behalf of a client.
        Checks for conflicts before saving and
        returns the new Appointment object.
        """
        from app.models.appointment import Appointment
        existing = Appointment.query.filter_by(staffID=self.employeeID).all()
        for appt in existing:
            if appt.status != 'cancelled' and appt.check_conflict(start_time, end_time):
                raise ValueError('That time slot is already booked')

        new_appt = Appointment(
            clientID    = client_id,
            serviceID   = service_id,
            staffID     = self.employeeID,
            startTime   = start_time,
            endTime     = end_time,
            appt_status = 'confirmed'
        )
        db.session.add(new_appt)
        db.session.commit()
        return new_appt

    def cancel_appointment(self, appt_id: int):
        """Cancels any appointment. Raises ValueError if not found or already cancelled."""
        from app.models.appointment import Appointment
        appt = Appointment.query.get(appt_id)
        if appt is None:
            raise ValueError('Appointment not found')
        if appt.status == 'cancelled':
            raise ValueError('Appointment is already cancelled')
        appt.status = 'cancelled'
        db.session.commit()

    def modify_appointment(self, appt_id: int,
                           new_start: datetime = None,
                           new_end: datetime   = None,
                           new_status: str     = None):
        """
        Updates time and/or status of an appointment.
        Only fields provided (not None) are changed.
        """
        from app.models.appointment import Appointment
        appt = Appointment.query.get(appt_id)
        if appt is None:
            raise ValueError('Appointment not found')

        if new_start and new_end:
            others = Appointment.query.filter(
                Appointment.apptID  != appt_id,
                Appointment.staffID == self.employeeID,
                Appointment.status  != 'cancelled'
            ).all()
            for other in others:
                if other.check_conflict(new_start, new_end):
                    raise ValueError('New time conflicts with an existing booking')
            appt.startTime = new_start
            appt.endTime   = new_end

        if new_status:
            appt.status = new_status

        db.session.commit()

    def view_customer_db(self) -> list:
        """Returns all clients in the system."""
        from app.models.client import Client
        return Client.query.all()

    def add_client_note(self, client_id: int, note_text: str):
        """
        Appends a timestamped note to a client's profile.
        """
        from app.models.client import Client
        client = Client.query.get(client_id)
        if client is None:
            raise ValueError('Client not found')
        timestamp  = datetime.now().strftime('%Y-%m-%d %H:%M')
        entry      = f'[{timestamp}] {note_text}'
        existing   = client.notes or ''
        client.notes = (existing + '\n' + entry) if existing else entry
        db.session.commit()
