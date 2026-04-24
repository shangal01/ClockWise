import json
from datetime import datetime, date, timedelta, time
from flask import (Blueprint, render_template, request,
                   redirect, url_for, flash, session)
from app import db
from app.models.client       import Client
from app.models.appointment  import Appointment
from app.models.service      import Service
from app.models.availability import Availability
from app.models.preference   import CustomerPreference

client_bp = Blueprint('client', __name__, url_prefix='/client')

# How many rows to show per page
PER_PAGE = 10


# Auth guard
def _require_client():
    if session.get('role') != 'client':
        return None
    return Client.query.get(session.get('userID'))


# Dashboard
@client_bp.route('/dashboard')
def dashboard():
    client = _require_client()
    if not client:
        return redirect(url_for('auth.login'))

    now           = datetime.now()
    all_appts     = Appointment.query.filter_by(clientID=client.clientID).all()
    upcoming      = sorted(
        [a for a in all_appts if a.startTime >= now and a.status != 'cancelled'],
        key=lambda a: a.startTime
    )
    next_appt     = upcoming[0] if upcoming else None
    prefs         = CustomerPreference.query.filter_by(
                        clientID=client.clientID).first()
    pref_dict     = prefs.get_preference() if prefs else None

    return render_template('client/dashboard.html',
        client         = client,
        upcoming_appts = upcoming[:5],
        upcoming_count = len(upcoming),
        total_count    = len(all_appts),
        next_appt      = next_appt,
        preferences    = pref_dict
    )


# Appointments list
@client_bp.route('/appointments')
def appointments():
    client = _require_client()
    if not client:
        return redirect(url_for('auth.login'))

    filter_by = request.args.get('filter', 'all')
    page      = request.args.get('page', 1, type=int)
    now       = datetime.now()
    query     = Appointment.query.filter_by(clientID=client.clientID)

    if filter_by == 'upcoming':
        query = query.filter(Appointment.startTime >= now,
                             Appointment.status    != 'cancelled')
    elif filter_by == 'completed':
        query = query.filter_by(status='completed')
    elif filter_by == 'cancelled':
        query = query.filter_by(status='cancelled')

    
    pagination = query.order_by(
        Appointment.startTime.desc()
    ).paginate(page=page, per_page=PER_PAGE, error_out=False)

    return render_template('client/appointments.html',
                           appointments = pagination.items,
                           pagination   = pagination,
                           filter       = filter_by)


# Appointment detail 
@client_bp.route('/appointments/<int:appt_id>')
def appointment_detail(appt_id):
    client = _require_client()
    if not client:
        return redirect(url_for('auth.login'))

    appt = Appointment.query.get_or_404(appt_id)
    if appt.clientID != client.clientID:
        flash('Appointment not found.', 'error')
        return redirect(url_for('client.appointments'))

    return render_template('appointment_detail.html',
                           appt=appt, notifications=appt.notifications)


# Cancel appointment
@client_bp.route('/appointments/<int:appt_id>/cancel', methods=['POST'])
def cancel_appointment(appt_id):
    client = _require_client()
    if not client:
        return redirect(url_for('auth.login'))
    try:
        client.cancel_appointment(appt_id)
        flash('Appointment cancelled.', 'success')
    except ValueError as e:
        flash(str(e), 'error')
    return redirect(url_for('client.appointments'))


# Modify appointment
@client_bp.route('/appointments/<int:appt_id>/modify', methods=['GET', 'POST'])
def modify_appointment(appt_id):
    client = _require_client()
    if not client:
        return redirect(url_for('auth.login'))

    appt = Appointment.query.get_or_404(appt_id)
    if appt.clientID != client.clientID:
        flash('Appointment not found.', 'error')
        return redirect(url_for('client.appointments'))

    if request.method == 'POST':
        try:
            new_start = datetime.fromisoformat(request.form['start_time'])
            new_end   = datetime.fromisoformat(request.form['end_time'])
            client.modify_appointment(appt_id, new_start, new_end)
            flash('Appointment updated.', 'success')
            return redirect(url_for('client.appointment_detail',
                                    appt_id=appt_id))
        except (ValueError, KeyError) as e:
            flash(str(e), 'error')

    available_slots = _build_slots_json()
    return render_template('client/modify_appointment.html',
                           appt=appt,
                           available_slots_json=json.dumps(available_slots))


# Book appointment
@client_bp.route('/book', methods=['GET', 'POST'])
def book():
    client = _require_client()
    if not client:
        return redirect(url_for('auth.login'))

    services = Service.query.filter_by(isActive=True).all()

    if request.method == 'POST':
        try:
            service_id = int(request.form['service_id'])
            start_time = datetime.fromisoformat(request.form['start_time'])
            end_time   = datetime.fromisoformat(request.form['end_time'])

            # Smart staff assignment
            staff_member = _assign_staff(start_time, end_time)

            if not staff_member:
                flash('No staff available for that time slot. '
                      'Please choose a different time.', 'error')
                return redirect(url_for('client.book'))

            new_appt = client.book_appointment(
                service_id, staff_member.employeeID, start_time, end_time
            )
            flash('Appointment booked! A confirmation email has been sent.',
                  'success')
            return redirect(url_for('client.appointment_detail',
                                    appt_id=new_appt.apptID))
        except (ValueError, KeyError) as e:
            flash(str(e), 'error')

    services_json   = json.dumps([
        {'id': s.serviceID, 'name': s.name,
         'price': s.price, 'duration': s.duration}
        for s in services
    ])
    available_slots = _build_slots_json()
    return render_template('client/book.html',
                           services=services,
                           services_json=services_json,
                           available_slots_json=json.dumps(available_slots))


#  Services list 
@client_bp.route('/services')
def services():
    client = _require_client()
    if not client:
        return redirect(url_for('auth.login'))
    svcs = Service.query.filter_by(isActive=True).all()
    return render_template('client/services.html', services=svcs)


# Profile 
@client_bp.route('/profile')
def profile():
    client = _require_client()
    if not client:
        return redirect(url_for('auth.login'))
    svcs  = Service.query.filter_by(isActive=True).all()
    prefs = CustomerPreference.query.filter_by(
                clientID=client.clientID).first()
    return render_template('client/profile.html',
                           client=client, services=svcs, preferences=prefs)


@client_bp.route('/profile/update', methods=['POST'])
def update_profile():
    client = _require_client()
    if not client:
        return redirect(url_for('auth.login'))
    try:
        client.email_val    = request.form.get('email',    client.email).strip()
        client.phone_val    = request.form.get('phone',    client.phone).strip()
        client.commPref_val = request.form.get('comm_pref', client.commPref)
        db.session.commit()
        flash('Profile updated.', 'success')
    except ValueError as e:
        flash(str(e), 'error')
    return redirect(url_for('client.profile'))


@client_bp.route('/profile/password', methods=['POST'])
def update_password():
    client = _require_client()
    if not client:
        return redirect(url_for('auth.login'))
    try:
        new_pw  = request.form.get('new_password', '')
        confirm = request.form.get('confirm_new',  '')
        if new_pw != confirm:
            raise ValueError('Passwords do not match')
        client.reset_password(new_pw)
        flash('Password updated.', 'success')
    except ValueError as e:
        flash(str(e), 'error')
    return redirect(url_for('client.profile'))


@client_bp.route('/preferences/update', methods=['POST'])
def update_preferences():
    client = _require_client()
    if not client:
        return redirect(url_for('auth.login'))
    try:
        pref_service  = request.form.get('pref_service')
        pref_time     = request.form.get('pref_time')
        prefs         = CustomerPreference.query.filter_by(
                            clientID=client.clientID).first()
        pref_time_obj = (datetime.strptime(pref_time, '%H:%M').time()
                         if pref_time else None)
        svc_id        = int(pref_service) if pref_service else None

        if prefs:
            prefs.update(new_service=svc_id, new_time=pref_time_obj)
        else:
            prefs = CustomerPreference(
                clientID     = client.clientID,
                prefService  = svc_id,
                prefTime     = pref_time_obj,
                comm_channel = client.commPref or 'email'
            )
            db.session.add(prefs)
            db.session.commit()
        flash('Preferences saved.', 'success')
    except Exception as e:
        flash(str(e), 'error')
    return redirect(url_for('client.profile'))


# smart staff assignment
def _assign_staff(start_time: datetime, end_time: datetime):

    from app.models.business_user import BusinessUser

    all_staff = BusinessUser.query.all()
    if not all_staff:
        return None

    day_start = datetime.combine(start_time.date(), datetime.min.time())
    day_end   = datetime.combine(start_time.date(), datetime.max.time())

    available = []
    for staff in all_staff:
        # Get all active appointments for this staff member
        their_appts = Appointment.query.filter(
            Appointment.staffID == staff.employeeID,
            Appointment.status.in_(['confirmed', 'modified'])
        ).all()

        # Check if any of them conflict with the requested slot
        has_conflict = any(
            a.check_conflict(start_time, end_time)
            for a in their_appts
        )
        if has_conflict:
            continue

        # Count how many appointments they have today
        todays_count = Appointment.query.filter(
            Appointment.staffID   == staff.employeeID,
            Appointment.startTime >= day_start,
            Appointment.startTime <= day_end,
            Appointment.status.in_(['confirmed', 'modified'])
        ).count()

        available.append((staff, todays_count))

    if not available:
        return None

    # Sort by fewest appointments today and return the least busy staff member
    available.sort(key=lambda x: x[1])
    return available[0][0]


# build time slot JSON
def _build_slots_json() -> dict:
  
    slots_map  = {}
    today      = date.today()
    all_slots  = Availability.query.filter_by(isBlocked=False).all()
    all_appts  = Appointment.query.filter(
                     Appointment.status.in_(['confirmed', 'modified'])
                 ).all()

    from app.models.business_user import BusinessUser
    staff_count = BusinessUser.query.count() or 1

    for i in range(60):
        day      = today + timedelta(days=i)
        day_str  = day.isoformat()
        day_name = day.strftime('%A')

        hours = next((s for s in all_slots
                      if str(s.date) == day_name), None)
        if not hours:
            continue

        slot_start = datetime.combine(day, hours.startTime)
        slot_end   = datetime.combine(day, hours.endTime)
        slots      = []
        current    = slot_start

        while current + timedelta(minutes=30) <= slot_end:
            end_dt = current + timedelta(minutes=30)

            # Count how many staff are booked during this window
            booked_staff = sum(
                1 for a in all_appts
                if a.startTime < end_dt and a.endTime > current
            )
            # Slot is unavailable only if every staff member is booked
            available = booked_staff < staff_count

            slots.append({
                'start'    : current.isoformat(),
                'end'      : end_dt.isoformat(),
                'label'    : current.strftime('%I:%M %p'),
                'available': available
            })
            current += timedelta(minutes=30)

        if slots:
            slots_map[day_str] = slots

    return slots_map
