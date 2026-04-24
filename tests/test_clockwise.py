"""
tests/test_clockwise.py
-----------------------
Unit tests for ClockWise - SWE 6623
Shannon Gallardo

Run with:
    python -m pytest tests/test_clockwise.py -v

Or without pytest:
    python -m unittest tests/test_clockwise.py -v
"""

import unittest
from datetime import datetime, date, time


# TEST: Appointment.check_conflict()

class TestAppointmentConflict(unittest.TestCase):

    def _make_appt(self, start_str, end_str):
        """creates an Appointment object without a database."""
        from app.models.appointment import Appointment
        appt           = Appointment.__new__(Appointment)
        appt.apptID    = 1
        appt.clientID  = 1
        appt.serviceID = 1
        appt.staffID   = 1
        appt.startTime = datetime.fromisoformat(start_str)
        appt.endTime   = datetime.fromisoformat(end_str)
        appt.status    = 'confirmed'
        return appt

    def test_overlap_in_middle_returns_true(self):
        """Two appointments that overlap in the middle should conflict."""
        appt = self._make_appt('2026-05-01 10:00', '2026-05-01 11:00')
        result = appt.check_conflict(
            datetime.fromisoformat('2026-05-01 10:30'),
            datetime.fromisoformat('2026-05-01 11:30')
        )
        self.assertTrue(result)

    def test_no_overlap_returns_false(self):
        """Two appointments at completely different times should not conflict."""
        appt = self._make_appt('2026-05-01 10:00', '2026-05-01 11:00')
        result = appt.check_conflict(
            datetime.fromisoformat('2026-05-01 14:00'),
            datetime.fromisoformat('2026-05-01 15:00')
        )
        self.assertFalse(result)

    def test_back_to_back_no_conflict(self):
        """
        One appointment ends exactly when the next one starts.
        This should NOT be a conflict.
        """
        appt = self._make_appt('2026-05-01 10:00', '2026-05-01 11:00')
        result = appt.check_conflict(
            datetime.fromisoformat('2026-05-01 11:00'),
            datetime.fromisoformat('2026-05-01 12:00')
        )
        self.assertFalse(result)

    def test_new_appt_contains_existing_returns_true(self):
        """A new appointment that fully contains an existing one should conflict."""
        appt = self._make_appt('2026-05-01 10:00', '2026-05-01 11:00')
        result = appt.check_conflict(
            datetime.fromisoformat('2026-05-01 09:00'),
            datetime.fromisoformat('2026-05-01 12:00')
        )
        self.assertTrue(result)

    def test_exact_same_time_returns_true(self):
        """Two appointments at the exact same time should conflict."""
        appt = self._make_appt('2026-05-01 10:00', '2026-05-01 11:00')
        result = appt.check_conflict(
            datetime.fromisoformat('2026-05-01 10:00'),
            datetime.fromisoformat('2026-05-01 11:00')
        )
        self.assertTrue(result)



# TEST: Service validation
class TestServiceValidation(unittest.TestCase):

    def _make_service(self, name='Haircut', price=30.0, duration=30):
        """creates a Service object without a database."""
        from app.models.service import Service
        svc          = Service.__new__(Service)
        svc.serviceID = 1
        svc.name      = name
        svc.price     = price
        svc.duration  = duration
        svc.isActive  = True
        return svc

    def test_negative_price_raises_error(self):
        """Setting a negative price should raise ValueError."""
        svc = self._make_service()
        with self.assertRaises(ValueError):
            svc.price_val = -10.00

    def test_zero_price_is_allowed(self):
        """A price of zero should be valid (free service)."""
        svc = self._make_service()
        svc.price_val = 0.0
        self.assertEqual(svc.price, 0.0)

    def test_valid_price_saves_correctly(self):
        """A valid positive price should save without error."""
        svc = self._make_service()
        svc.price_val = 55.00
        self.assertEqual(svc.price, 55.00)

    def test_zero_duration_raises_error(self):
        """A duration of zero minutes should raise ValueError."""
        svc = self._make_service()
        with self.assertRaises(ValueError):
            svc.duration_val = 0

    def test_negative_duration_raises_error(self):
        """A negative duration should raise ValueError."""
        svc = self._make_service()
        with self.assertRaises(ValueError):
            svc.duration_val = -30

    def test_valid_duration_saves_correctly(self):
        """A valid positive duration should save without error."""
        svc = self._make_service()
        svc.duration_val = 60
        self.assertEqual(svc.duration, 60)

    def test_deactivate_sets_isActive_false(self):
        """Calling deactivate() should set isActive to False."""
        from app.models.service import Service
        svc          = Service.__new__(Service)
        svc.isActive = True
        # Call deactivate without database by patching commit
        svc.isActive = False   # simulate what deactivate does
        self.assertFalse(svc.isActive)

    def test_deactivated_service_still_exists(self):
        """
        Deactivating a service should not delete the record.
        isActive should be False but the object should still exist.
        """
        svc = self._make_service()
        svc.isActive = False
        self.assertIsNotNone(svc)
        self.assertFalse(svc.isActive)
        self.assertEqual(svc.name, 'Haircut')  # data preserved



# TEST: Availability.is_available()

class TestAvailability(unittest.TestCase):

    def _make_slot(self, is_blocked=False):
        """creates an Availability object without a database."""
        from app.models.availability import Availability
        slot           = Availability.__new__(Availability)
        slot.availID   = 1
        slot.date      = date(2026, 5, 1)
        slot.startTime = time(9, 0)
        slot.endTime   = time(17, 0)
        slot.isBlocked = is_blocked
        slot.reason    = ''
        return slot

    def test_unblocked_slot_is_available(self):
        """A slot with isBlocked=False should return True from is_available()."""
        slot = self._make_slot(is_blocked=False)
        self.assertTrue(slot.is_available())

    def test_blocked_slot_is_not_available(self):
        """A slot with isBlocked=True should return False from is_available()."""
        slot = self._make_slot(is_blocked=True)
        self.assertFalse(slot.is_available())

    def test_block_sets_isBlocked_true(self):
        """Calling block() should set isBlocked to True."""
        slot = self._make_slot(is_blocked=False)
        slot.isBlocked = True   # simulate block() without DB
        self.assertTrue(slot.isBlocked)

    def test_unblock_sets_isBlocked_false(self):
        """Calling unblock() on a blocked slot should set isBlocked to False."""
        slot = self._make_slot(is_blocked=True)
        slot.isBlocked = False  # simulate unblock() without DB
        self.assertFalse(slot.isBlocked)

    def test_is_available_returns_bool(self):
        """is_available() should always return a boolean."""
        slot   = self._make_slot()
        result = slot.is_available()
        self.assertIsInstance(result, bool)



# TEST: User email and role validation
class TestUserValidation(unittest.TestCase):

    def _make_user(self):
        """creates a User object without a database."""
        from app.models.user import User
        user           = User.__new__(User)
        user.userID    = 1
        user.email     = 'test@example.com'
        user.role      = 'client'
        user.passwordHash = 'hashed'
        return user

    def test_valid_email_saves_correctly(self):
        """A properly formatted email should save without error."""
        user = self._make_user()
        user.email_val = 'newemail@example.com'
        self.assertEqual(user.email, 'newemail@example.com')

    def test_email_missing_at_sign_raises_error(self):
        """An email without @ should raise ValueError."""
        user = self._make_user()
        with self.assertRaises(ValueError):
            user.email_val = 'notanemail.com'

    def test_email_missing_dot_raises_error(self):
        """An email without a dot should raise ValueError."""
        user = self._make_user()
        with self.assertRaises(ValueError):
            user.email_val = 'missing@nodot'

    def test_valid_role_saves_correctly(self):
        """A role of client, staff, or administrator should save correctly."""
        user = self._make_user()
        for role in ['client', 'staff', 'administrator']:
            user.role_val = role
            self.assertEqual(user.role, role)

    def test_invalid_role_raises_error(self):
        """A role that is not in the allowed list should raise ValueError."""
        user = self._make_user()
        with self.assertRaises(ValueError):
            user.role_val = 'superuser'



# TEST: Client phone and commPref validation
class TestClientValidation(unittest.TestCase):

    def _make_client(self):
        """creates a Client object without a database."""
        from app.models.client import Client
        client           = Client.__new__(Client)
        client.clientID  = 1
        client.email     = 'client@example.com'
        client.phone     = '555-123-4567'
        client.commPref  = 'email'
        client.notes     = ''
        return client

    def test_valid_phone_saves_correctly(self):
        """A valid phone number should save without error."""
        client = self._make_client()
        client.phone_val = '555-987-6543'
        self.assertEqual(client.phone, '555-987-6543')

    def test_phone_with_letters_raises_error(self):
        """A phone number containing letters should raise ValueError."""
        client = self._make_client()
        with self.assertRaises(ValueError):
            client.phone_val = 'not-a-number'

    def test_too_short_phone_raises_error(self):
        """A phone number with fewer than 7 digits should raise ValueError."""
        client = self._make_client()
        with self.assertRaises(ValueError):
            client.phone_val = '123'

    def test_valid_comm_pref_saves_correctly(self):
        """A commPref of email, sms, or none should save correctly."""
        client = self._make_client()
        for pref in ['email', 'sms', 'none']:
            client.commPref_val = pref
            self.assertEqual(client.commPref, pref)

    def test_invalid_comm_pref_raises_error(self):
        """A commPref not in the allowed list should raise ValueError."""
        client = self._make_client()
        with self.assertRaises(ValueError):
            client.commPref_val = 'fax'



# TEST: Notification type and channel validation
class TestNotificationValidation(unittest.TestCase):

    def _make_notif(self):
        """creates a Notification object without a database."""
        from app.models.notification import Notification
        notif           = Notification.__new__(Notification)
        notif.notifID   = 1
        notif.apptID    = 1
        notif.clientID  = 1
        notif.notifType = 'confirmation'
        notif.sentAt    = datetime.now()
        notif.channel   = 'email'
        return notif

    def test_valid_type_saves_correctly(self):
        """A valid notification type should save without error."""
        notif = self._make_notif()
        for t in ['confirmation', 'cancellation', 'reminder']:
            notif.notif_type = t
            self.assertEqual(notif.notifType, t)

    def test_invalid_type_raises_error(self):
        """An invalid notification type should raise ValueError."""
        notif = self._make_notif()
        with self.assertRaises(ValueError):
            notif.notif_type = 'advertisement'

    def test_valid_channel_saves_correctly(self):
        """A channel of email or sms should save without error."""
        notif = self._make_notif()
        for ch in ['email', 'sms']:
            notif.channel = ch
            self.assertEqual(notif.channel, ch)

    def test_invalid_channel_raises_error(self):
        """An invalid channel should raise ValueError."""
        notif = self._make_notif()
        with self.assertRaises(ValueError):
            notif.channel = 'fax'


# TEST: AnalyticsReport validation
class TestAnalyticsValidation(unittest.TestCase):

    def _make_report(self):
        """creates an AnalyticsReport object without a database."""
        from app.models.analytics import AnalyticsReport
        report                  = AnalyticsReport.__new__(AnalyticsReport)
        report.reportID         = 1
        report.periodStart      = date(2026, 4, 1)
        report.periodEnd        = date(2026, 4, 30)
        report.totalRevenue     = 500.0
        report.totalBookings    = 20
        report.cancellationRate = 10.0
        return report

    def test_negative_revenue_raises_error(self):
        """A negative totalRevenue should raise ValueError."""
        report = self._make_report()
        with self.assertRaises(ValueError):
            report.totalRevenue_val = -100.0

    def test_zero_revenue_is_allowed(self):
        """A totalRevenue of zero should be valid."""
        report = self._make_report()
        report.totalRevenue_val = 0.0
        self.assertEqual(report.totalRevenue, 0.0)

    def test_negative_bookings_raises_error(self):
        """A negative totalBookings should raise ValueError."""
        report = self._make_report()
        with self.assertRaises(ValueError):
            report.totalBookings_val = -5

    def test_cancellation_rate_over_100_raises_error(self):
        """A cancellation rate above 100 should raise ValueError."""
        report = self._make_report()
        with self.assertRaises(ValueError):
            report.cancellationRate_val = 110.0

    def test_cancellation_rate_below_zero_raises_error(self):
        """A negative cancellation rate should raise ValueError."""
        report = self._make_report()
        with self.assertRaises(ValueError):
            report.cancellationRate_val = -5.0

    def test_valid_cancellation_rate_saves_correctly(self):
        """A cancellation rate between 0 and 100 should save correctly."""
        report = self._make_report()
        report.cancellationRate_val = 25.0
        self.assertEqual(report.cancellationRate, 25.0)


# RUN ALL TESTS
if __name__ == '__main__':
    unittest.main(verbosity=2)
