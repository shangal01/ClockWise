import csv
from datetime import datetime
from app import db


class AnalyticsReport(db.Model):
    __tablename__ = 'AnalyticsReport'

    reportID         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    periodStart      = db.Column(db.Date,    nullable=False)
    periodEnd        = db.Column(db.Date,    nullable=False)
    totalRevenue     = db.Column(db.Float,   nullable=False, default=0.0)
    totalBookings    = db.Column(db.Integer, nullable=False, default=0)
    cancellationRate = db.Column(db.Float,   nullable=False, default=0.0)

    def __init__(self, periodStart, periodEnd,
                 totalRevenue: float = 0.0,
                 totalBookings: int = 0,
                 cancellationRate: float = 0.0):
        self.periodStart      = periodStart
        self.periodEnd        = periodEnd
        self.totalRevenue     = totalRevenue
        self.totalBookings    = totalBookings
        self.cancellationRate = cancellationRate

    # ── Methods ───────────────────────────────
    def generate(self):
        """
        Queries the database for the report period and calculates:
        - totalRevenue from completed appointments
        - totalBookings (non-cancelled count)
        - cancellationRate as a percentage
        Saves the result to the database.
        """
        from app.models.appointment import Appointment
        from app.models.service     import Service

        all_appts = Appointment.query.filter(
            Appointment.startTime >= datetime.combine(
                self.periodStart, datetime.min.time()),
            Appointment.startTime <= datetime.combine(
                self.periodEnd, datetime.max.time())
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

        self.totalRevenue     = round(revenue, 2)
        self.totalBookings    = total - len(cancelled)
        self.cancellationRate = round(cancel_rate, 2)

        db.session.add(self)
        db.session.commit()

    def get_trending_services(self) -> list:
        """
        Returns services ranked by booking volume within the report period.
        """
        from app.models.appointment import Appointment
        from app.models.service     import Service

        appts = Appointment.query.filter(
            Appointment.startTime >= datetime.combine(
                self.periodStart, datetime.min.time()),
            Appointment.startTime <= datetime.combine(
                self.periodEnd, datetime.max.time()),
            Appointment.status != 'cancelled'
        ).all()

        data = {}
        for appt in appts:
            svc = Service.query.get(appt.serviceID)
            if svc is None:
                continue
            sid = appt.serviceID
            if sid not in data:
                data[sid] = {'serviceID': sid, 'name': svc.name,
                             'bookings': 0, 'revenue': 0.0}
            data[sid]['bookings'] += 1
            data[sid]['revenue']  += svc.price

        ranked = sorted(data.values(), key=lambda x: x['bookings'], reverse=True)
        for item in ranked:
            item['revenue'] = round(item['revenue'], 2)
        return ranked

    def export_report(self, file_path: str = 'analytics_report.csv') -> str:
        """
        Exports summary metrics and trending services and returns the file path.
        Raises RuntimeError if writing fails.
        """
        try:
            trending = self.get_trending_services()
            with open(file_path, mode='w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['ClockWise Analytics Report'])
                writer.writerow(['Period Start',      self.periodStart])
                writer.writerow(['Period End',        self.periodEnd])
                writer.writerow(['Total Revenue',     f'${self.totalRevenue:.2f}'])
                writer.writerow(['Total Bookings',    self.totalBookings])
                writer.writerow(['Cancellation Rate', f'{self.cancellationRate:.1f}%'])
                writer.writerow([])
                writer.writerow(['Trending Services'])
                writer.writerow(['Rank', 'Service Name', 'Bookings', 'Revenue'])
                for rank, svc in enumerate(trending, start=1):
                    writer.writerow([rank, svc['name'],
                                     svc['bookings'], f"${svc['revenue']:.2f}"])
            return file_path
        except IOError as e:
            raise RuntimeError(f'Failed to export report: {str(e)}')
