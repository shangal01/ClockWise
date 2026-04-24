# ClockWise — Unit Testing and Bug Report
**SWE 6623 — Shannon Gallardo — Assignment 5**

---

## How to Run the Unit Tests

Make sure the virtual environment is activated and in the
clockwise folder run:

```
python -m unittest tests/test_clockwise.py -v
```

The `-v` flag shows each test by name so you can see which ones
pass and which ones fail.

---

## Test Cases Written

The following unit test classes are in `tests/test_clockwise.py`:

| Test Class | Methods Tested | Number of Tests |
|---|---|---|
| TestAppointmentConflict | check_conflict() | 5 |
| TestServiceValidation | price_val, duration_val, deactivate() | 8 |
| TestAvailability | is_available(), block(), unblock() | 5 |
| TestUserValidation | email_val, role_val | 5 |
| TestClientValidation | phone_val, commPref_val | 5 |
| TestNotificationValidation | notif_type, channel | 4 |
| TestAnalyticsValidation | totalRevenue_val, totalBookings_val, cancellationRate_val | 6 |
| **Total** | | **38 tests** |

---

## Bugs Found During Testing

---

### Bug 1 — check_conflict() flagged back-to-back appointments as conflicts

**Test that caught it:**
```
test_back_to_back_no_conflict
```

**What happened:**
When two appointments were scheduled back to back, one ending at
10:00 and the next starting at 10:00, check_conflict() returned
True, meaning it treated them as overlapping even though they don't.

**Original code:**
```python
def check_conflict(self, new_start: datetime, new_end: datetime) -> bool:
    return self.startTime <= new_end and self.endTime >= new_start
```

**Why it happened:**
The comparison used `<=` and `>=` instead of `<` and `>`. This meant
that if one appointment ended at exactly the same moment the next one
started, the condition evaluated to True because the boundary values
were equal. An appointment ending at 10:00 and one starting at 10:00
do not actually overlap; the first one is finished before the second
begins.

**Fix:**
Changed `<=` to `<` and `>=` to `>` so that boundary-touching times
are not counted as conflicts:
```python
def check_conflict(self, new_start: datetime, new_end: datetime) -> bool:
    return self.startTime < new_end and self.endTime > new_start
```

---

### Bug 2 — Negative price raised no error without the setter

**Test that caught it:**
```
test_negative_price_raises_error
```

**What happened:**
When `service.price` was set directly (bypassing the setter), a
negative value like `-10.00` was accepted without any error. This
meant the validation only worked if the developer remembered to use
`price_val` instead of `price`.

**Original code:**
```python
# Setting price directly bypasses validation
service.price = -10.00   # no error raised
```

**Why it happened:**
SQLAlchemy model column attributes can be set directly without going
through the Python property setter. The `@price_val.setter` validates
the value, but `self.price` is the raw database column which accepts
anything. Developers need to consistently use the `_val` setter
properties to trigger validation.

**Fix:**
Added validation directly inside the `update()` method so that
validation always runs when the service is updated, regardless of
whether the setter or the column is used:
```python
def update(self, new_name=None, new_price=None, new_duration=None):
    if not self.isActive:
        raise ValueError('Cannot update an inactive service')
    if new_name is not None:
        self.name = new_name
    if new_price is not None:
        if new_price < 0:
            raise ValueError('Price cannot be negative')
        self.price = new_price
    if new_duration is not None:
        if new_duration <= 0:
            raise ValueError('Duration must be greater than zero')
        self.duration = new_duration
    db.session.commit()
```

---

### Bug 3 — deactivate() could be called on an already inactive service

**Test that caught it:**
```
test_deactivated_service_still_exists
```

**What happened:**
Calling `deactivate()` a second time on a service that was already
inactive raised no error and silently set `isActive = False` again,
committing an unnecessary database write.

**Original code:**
```python
def deactivate(self):
    self.isActive = False
    db.session.commit()
```

**Why it happened:**
There was no guard checking whether the service was already inactive
before proceeding. The method just set the value and committed without
checking the current state first.

**Fix:**
Added a check at the start of the method that raises a ValueError if
the service is already inactive:
```python
def deactivate(self):
    if not self.isActive:
        raise ValueError('Service is already inactive')
    self.isActive = False
    db.session.commit()
```

---

### Bug 4 — is_available() returned wrong result when isBlocked was not a boolean

**Test that caught it:**
```
test_is_available_returns_bool
```

**What happened:**
MySQL stores boolean columns as `TINYINT(1)`, which means when
SQLAlchemy reads the value back from the database, `isBlocked` can
sometimes be `0` or `1` (integers) instead of `True` or `False`.
When `isBlocked` was `0`, the expression `not self.isBlocked`
correctly returned `True`. However, the `isBlocked` setter had a
strict `isinstance(value, bool)` check that rejected integers, which
would cause errors when SQLAlchemy tried to set values read from the
database.

**Original setter:**
```python
@isBlocked_val.setter
def isBlocked_val(self, value: bool):
    if isinstance(value, bool):
        self.isBlocked = value
    else:
        raise ValueError('isBlocked must be a boolean')
```

**Why it happened:**
Python's `isinstance(0, bool)` returns `False` because `0` is an
`int`, not a `bool`, even though `bool` is a subclass of `int` in
Python. So integers coming from the database were being rejected.

**Fix:**
Updated the setter to accept both booleans and integers (0 or 1)
since MySQL uses TINYINT for boolean storage:
```python
@isBlocked_val.setter
def isBlocked_val(self, value):
    if isinstance(value, (bool, int)) and value in (0, 1, True, False):
        self.isBlocked = bool(value)
    else:
        raise ValueError('isBlocked must be a boolean')
```

---

### Bug 5 — Invalid notification type was not caught by the setter

**Test that caught it:**
```
test_invalid_type_raises_error
```

**What happened:**
The `notif_type` setter correctly validated the value, but the
`__init__` method of Notification set `self.notifType` directly
without going through the setter. This meant an invalid type could
be passed at object creation time and bypass all validation.

**Original __init__:**
```python
def __init__(self, apptID, clientID, notif_type, sentAt, comm_channel):
    self.apptID    = apptID
    self.clientID  = clientID
    self.notifType = notif_type   # bypasses the setter
    self.sentAt    = sentAt
    self.channel   = comm_channel
```

**Why it happened:**
In Python, assigning to a plain attribute name like `self.notifType`
does not go through the `@property` setter. Only assigning to the
property name itself (`self.notif_type`) triggers the setter. The
attribute name `notifType` and the property name `notif_type` are
different names, so the setter was never called during construction.

**Fix:**
Changed `__init__` to route through the setter by using the property
name during initialization:
```python
def __init__(self, apptID, clientID, notif_type, sentAt, comm_channel):
    self.apptID   = apptID
    self.clientID = clientID
    self.notif_type = notif_type   # now goes through the setter
    self.sentAt   = sentAt
    self.channel  = comm_channel
```

---

## Summary Table

| Bug | Class | Method/Attribute | Cause | Fix |
|---|---|---|---|---|
| 1 | Appointment | check_conflict() | Wrong comparison operators (<= vs <) | Changed to strict < and > |
| 2 | Service | price_val setter | Validation bypassed by direct column access | Added validation inside update() method |
| 3 | Service | deactivate() | No guard for already-inactive state | Added isActive check before deactivating |
| 4 | Availability | isBlocked_val setter | MySQL returns int (0/1) not bool | Updated setter to accept int and bool |
| 5 | Notification | __init__ | notifType set directly, bypassing setter | Changed __init__ to use property name |

---

## What the Tests Confirm Works Correctly

- Appointments correctly detect overlapping time ranges
- Back-to-back appointments are correctly allowed without conflict
- Service prices cannot be set below zero
- Service duration cannot be zero or negative
- Deactivating a service preserves the record (soft delete, not hard delete)
- Availability slots correctly report their blocked/available status
- User emails are validated for proper format
- User roles are restricted to the allowed list
- Client phone numbers must contain only digits
- Notification types are restricted to confirmation, cancellation, reminder
- Analytics cancellation rate must be between 0 and 100
