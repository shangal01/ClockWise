from datetime import datetime, time
from app import db
from app.models.business_user import BusinessUser


class Administrator(BusinessUser):
    __tablename__ = 'Administrator'

    adminID    = db.Column(db.Integer, db.ForeignKey('BusinessUser.employeeID'),
                           primary_key=True)
    adminLevel = db.Column(db.Integer, nullable=False, default=1)

    __mapper_args__ = {'polymorphic_identity': 'administrator'}

    def __init__(self, email: str, password: str,
                 department: str, adminLevel: int = 1):
        super().__init__(email, password, department)
        self.role       = 'administrator'
        self.adminLevel = adminLevel

    # Getter
    @property
    def adminLevel_val(self):
        return self.adminLevel

    # Setter
    @adminLevel_val.setter
    def adminLevel_val(self, value: int):
        if value >= 1:
            self.adminLevel = value
        else:
            raise ValueError('Admin level must be at least 1')

    # Methods
    def set_business_hours(self, weekday: str,
                           start_time: time, end_time: time):
        """
        Creates or updates the open business hours for a given weekday.
        weekday is a string like 'Monday', 'Tuesday', etc.
        """
        from app.models.availability import Availability
        existing = Availability.query.filter_by(
            date=weekday, isBlocked=False
        ).first()
        if existing:
            existing.startTime = start_time
            existing.endTime   = end_time
        else:
            new_slot = Availability(
                avail_date = weekday,
                startTime  = start_time,
                endTime    = end_time,
                isBlocked  = False,
                reason     = ''
            )
            db.session.add(new_slot)
        db.session.commit()

    def block_time_slot(self, avail_date,
                        start_time=None, end_time=None,
                        reason: str = 'Blocked by administrator'):
        """
        Blocks a specific date or time window.
        If start_time and end_time are omitted, the entire day is blocked.
        """
        from app.models.availability import Availability
        if start_time and end_time:
            slot = Availability.query.filter_by(
                date=avail_date,
                startTime=start_time,
                endTime=end_time
            ).first()
            if slot:
                slot.isBlocked = True
                slot.reason    = reason
            else:
                db.session.add(Availability(
                    avail_date = avail_date,
                    startTime  = start_time,
                    endTime    = end_time,
                    isBlocked  = True,
                    reason     = reason
                ))
        else:
            slots = Availability.query.filter_by(date=avail_date).all()
            for s in slots:
                s.isBlocked = True
                s.reason    = reason
            if not slots:
                db.session.add(Availability(
                    avail_date = avail_date,
                    startTime  = time(0, 0),
                    endTime    = time(23, 59),
                    isBlocked  = True,
                    reason     = reason
                ))
        db.session.commit()

    def add_service(self, service_name: str,
                    price: float, duration: int):
        """
        Creates a new active service.
        Raises ValueError for invalid price or duration.
        Returns the new Service object.
        """
        from app.models.service import Service
        if price < 0:
            raise ValueError('Price cannot be negative')
        if duration <= 0:
            raise ValueError('Duration must be greater than zero')
        svc = Service(
            service_name = service_name,
            price        = price,
            duration     = duration,
            isActive     = True
        )
        db.session.add(svc)
        db.session.commit()
        return svc

    def modify_service(self, service_id: int,
                       new_name: str     = None,
                       new_price: float  = None,
                       new_duration: int = None):
        """
        Updates one or more fields on an existing active service.
        Raises ValueError if the service is not found or is inactive.
        """
        from app.models.service import Service
        svc = Service.query.get(service_id)
        if svc is None:
            raise ValueError('Service not found')
        if not svc.isActive:
            raise ValueError('Cannot modify an inactive service')
        if new_name is not None:
            if len(new_name) == 0:
                raise ValueError('Service name cannot be empty')
            svc.name = new_name
        if new_price is not None:
            if new_price < 0:
                raise ValueError('Price cannot be negative')
            svc.price = new_price
        if new_duration is not None:
            if new_duration <= 0:
                raise ValueError('Duration must be greater than zero')
            svc.duration = new_duration
        db.session.commit()

    def delete_service(self, service_id: int):
        """
        Soft-deletes a service by setting isActive = False.
        The record is kept to preserve historical appointment data (FR10).
        Raises ValueError if the service is not found.
        """
        from app.models.service import Service
        svc = Service.query.get(service_id)
        if svc is None:
            raise ValueError('Service not found')
        svc.deactivate()
        db.session.commit()

    def view_analytics(self, period_start, period_end) -> dict:
        """
        Generates a summary analytics report for the given date range.
        Returns a dict with total_revenue, total_bookings,
        cancellation_rate, and trending_services.
        """
        from app.models.appointment import Appointment
        from app.models.service     import Service

        all_appts = Appointment.query.filter(
            Appointment.startTime >= datetime.combine(
                period_start, datetime.min.time()),
            Appointment.startTime <= datetime.combine(
                period_end, datetime.max.time())
        ).all()

        total     = len(all_appts)
        cancelled = [a for a in all_appts if a.status == 'cancelled']
        completed = [a for a in all_appts if a.status == 'completed']

        revenue = 0.0
        for appt in completed:
            svc = Service.query.get(appt.serviceID)
            if svc:
                revenue += svc.price

        cancel_rate = (len(cancelled) / total * 100) if total > 0 else 0.0

        counts = {}
        for appt in all_appts:
            if appt.status != 'cancelled':
                counts[appt.serviceID] = counts.get(appt.serviceID, 0) + 1

        trending = sorted(counts.items(), key=lambda x: x[1], reverse=True)
        trending_services = [
            {'serviceID': sid, 'bookings': cnt}
            for sid, cnt in trending
        ]

        return {
            'total_revenue'     : round(revenue, 2),
            'total_bookings'    : total - len(cancelled),
            'cancellation_rate' : round(cancel_rate, 2),
            'trending_services' : trending_services
        }
