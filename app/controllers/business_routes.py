import json
from datetime import datetime, date, timedelta
from flask import (Blueprint, render_template, request,
                   redirect, url_for, flash, session, send_file)
from app import db
from app.models.client        import Client
from app.models.business_user import BusinessUser
from app.models.administrator import Administrator
from app.models.appointment   import Appointment
from app.models.service       import Service
from app.models.availability  import Availability
from app.models.analytics     import AnalyticsReport

business = Blueprint('business', __name__, url_prefix='/business')


# Auth guards
def _require_staff():
    """Returns BusinessUser if logged in as staff or administrator, else None."""
    if session.get('role') not in ('staff', 'administrator'):
        return None
    return BusinessUser.query.get(session.get('userID'))

def _require_admin():
    """Returns Administrator if logged in as administrator, else None."""
    if session.get('role') != 'administrator':
        return None
    return Administrator.query.get(session.get('userID'))


# Dashboard
@business.route('/dashboard')
def dashboard():
    staff = _require_staff()
    if not staff:
        return redirect(url_for('auth.login'))

    today         = date.today()
    today_start   = datetime.combine(today, datetime.min.time())
    today_end     = datetime.combine(today, datetime.max.time())
    week_end      = datetime.combine(today + timedelta(days=7), datetime.max.time())

    todays_appts  = Appointment.query.filter(
        Appointment.startTime >= today_start,
        Appointment.startTime <= today_end
    ).order_by(Appointment.startTime).all()

    week_appts    = Appointment.query.filter(
        Appointment.startTime >= today_start,
        Appointment.startTime <= week_end,
        Appointment.status    != 'cancelled'
    ).all()

    month_start   = datetime.combine(today.replace(day=1), datetime.min.time())
    completed     = Appointment.query.filter(
        Appointment.startTime >= month_start,
        Appointment.status    == 'completed'
    ).all()
    monthly_rev   = sum(
        (a.service.price for a in completed if a.service), 0.0
    )

    recent_clients = Client.query.order_by(Client.clientID.desc()).limit(5).all()

    return render_template('business/dashboard.html',
        today          = today,
        todays_appts   = todays_appts,
        today_count    = len(todays_appts),
        week_count     = len(week_appts),
        client_count   = Client.query.count(),
        monthly_revenue= monthly_rev,
        recent_clients = recent_clients
    )


# Appointments list + calendar
@business.route('/appointments')
def appointments():
    staff = _require_staff()
    if not staff:
        return redirect(url_for('auth.login'))

    filter_by = request.args.get('filter', 'all')
    today     = datetime.now()
    query     = Appointment.query

    if filter_by == 'today':
        query = query.filter(
            Appointment.startTime >= datetime.combine(date.today(), datetime.min.time()),
            Appointment.startTime <= datetime.combine(date.today(), datetime.max.time())
        )
    elif filter_by == 'upcoming':
        query = query.filter(Appointment.startTime >= today,
                             Appointment.status != 'cancelled')
    elif filter_by == 'cancelled':
        query = query.filter_by(status='cancelled')

    appts  = query.order_by(Appointment.startTime.desc()).all()

    # Build FullCalendar event objects
    events = [
        {
            'title'         : (a.service.name if a.service else 'Appointment'),
            'start'         : a.startTime.isoformat(),
            'end'           : a.endTime.isoformat(),
            'extendedProps' : {'apptID': a.apptID, 'status': a.status}
        }
        for a in Appointment.query.filter(
            Appointment.status != 'cancelled'
        ).all()
    ]

    return render_template('business/appointments.html',
                           appointments=appts,
                           filter=filter_by,
                           calendar_events_json=json.dumps(events))


#Appointment detail
@business.route('/appointments/<int:appt_id>')
def appointment_detail(appt_id):
    staff = _require_staff()
    if not staff:
        return redirect(url_for('auth.login'))
    appt  = Appointment.query.get_or_404(appt_id)
    return render_template('appointment_detail.html',
                           appt=appt,
                           notifications=appt.notifications)


# New appointment
@business.route('/appointments/new', methods=['GET', 'POST'])
def new_appointment():
    staff = _require_staff()
    if not staff:
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        try:
            client_id  = int(request.form['client_id'])
            service_id = int(request.form['service_id'])
            start_time = datetime.fromisoformat(request.form['start_time'])
            end_time   = datetime.fromisoformat(request.form['end_time'])
            new_appt   = staff.add_appointment(
                client_id, service_id, start_time, end_time
            )
            flash('Appointment created.', 'success')
            return redirect(url_for('business.appointment_detail',
                                    appt_id=new_appt.apptID))
        except (ValueError, KeyError) as e:
            flash(str(e), 'error')

    return render_template('business/appointment_form.html',
                           appt=None,
                           clients=Client.query.all(),
                           services=Service.query.filter_by(isActive=True).all())


# Edit appointment
@business.route('/appointments/<int:appt_id>/edit', methods=['GET', 'POST'])
def edit_appointment(appt_id):
    staff = _require_staff()
    if not staff:
        return redirect(url_for('auth.login'))

    appt = Appointment.query.get_or_404(appt_id)

    if request.method == 'POST':
        try:
            new_start  = datetime.fromisoformat(request.form['start_time'])
            new_end    = datetime.fromisoformat(request.form['end_time'])
            new_status = request.form.get('status')
            staff.modify_appointment(appt_id,
                                     new_start=new_start,
                                     new_end=new_end,
                                     new_status=new_status)
            flash('Appointment updated.', 'success')
            return redirect(url_for('business.appointment_detail',
                                    appt_id=appt_id))
        except (ValueError, KeyError) as e:
            flash(str(e), 'error')

    return render_template('business/appointment_form.html',
                           appt=appt,
                           clients=Client.query.all(),
                           services=Service.query.filter_by(isActive=True).all())


# Cancel appointment
@business.route('/appointments/<int:appt_id>/cancel', methods=['POST'])
def cancel_appointment(appt_id):
    staff = _require_staff()
    if not staff:
        return redirect(url_for('auth.login'))
    try:
        staff.cancel_appointment(appt_id)
        flash('Appointment cancelled.', 'success')
    except ValueError as e:
        flash(str(e), 'error')
    return redirect(url_for('business.appointments'))


# Mark complete
@business.route('/appointments/<int:appt_id>/complete', methods=['POST'])
def complete_appointment(appt_id):
    staff = _require_staff()
    if not staff:
        return redirect(url_for('auth.login'))
    appt = Appointment.query.get_or_404(appt_id)
    appt.status = 'completed'
    db.session.commit()
    flash('Appointment marked as complete.', 'success')
    return redirect(url_for('business.appointment_detail', appt_id=appt_id))


# Customer database
@business.route('/customers')
def customers():
    staff = _require_staff()
    if not staff:
        return redirect(url_for('auth.login'))
    return render_template('business/customers.html',
                           clients=Client.query.all())


# Customer profile 
@business.route('/customers/<int:client_id>')
def customer_profile(client_id):
    staff = _require_staff()
    if not staff:
        return redirect(url_for('auth.login'))
    client = Client.query.get_or_404(client_id)
    appts  = Appointment.query.filter_by(
                 clientID=client_id
             ).order_by(Appointment.startTime.desc()).all()
    return render_template('business/customer_profile.html',
                           client=client, appointments=appts)


# client notes
@business.route('/customers/<int:client_id>/note', methods=['POST'])
def add_client_note(client_id):
    staff = _require_staff()
    if not staff:
        return redirect(url_for('auth.login'))
    note_text = request.form.get('note_text', '').strip()
    if note_text:
        try:
            staff.add_client_note(client_id, note_text)
            flash('Note added.', 'success')
        except ValueError as e:
            flash(str(e), 'error')
    return redirect(url_for('business.customer_profile', client_id=client_id))


# Services
@business.route('/services')
def services():
    admin = _require_admin()
    if not admin:
        flash('Administrator access required.', 'error')
        return redirect(url_for('business.dashboard'))
    return render_template('business/services.html',
                           services=Service.query.all())


@business.route('/services/add', methods=['POST'])
def add_service():
    admin = _require_admin()
    if not admin:
        return redirect(url_for('auth.login'))
    try:
        admin.add_service(
            service_name = request.form['service_name'].strip(),
            price        = float(request.form['price']),
            duration     = int(request.form['duration'])
        )
        flash('Service added.', 'success')
    except (ValueError, KeyError) as e:
        flash(str(e), 'error')
    return redirect(url_for('business.services'))


@business.route('/services/<int:service_id>/edit', methods=['POST'])
def edit_service(service_id):
    admin = _require_admin()
    if not admin:
        return redirect(url_for('auth.login'))
    try:
        admin.modify_service(
            service_id   = service_id,
            new_name     = request.form.get('service_name'),
            new_price    = float(request.form['price'])    if request.form.get('price')    else None,
            new_duration = int(request.form['duration'])   if request.form.get('duration') else None
        )
        flash('Service updated.', 'success')
    except (ValueError, KeyError) as e:
        flash(str(e), 'error')
    return redirect(url_for('business.services'))


@business.route('/services/<int:service_id>/deactivate', methods=['POST'])
def deactivate_service(service_id):
    admin = _require_admin()
    if not admin:
        return redirect(url_for('auth.login'))
    try:
        admin.delete_service(service_id)
        flash('Service deactivated.', 'success')
    except ValueError as e:
        flash(str(e), 'error')
    return redirect(url_for('business.services'))


@business.route('/services/<int:service_id>/activate', methods=['POST'])
def activate_service(service_id):
    admin = _require_admin()
    if not admin:
        return redirect(url_for('auth.login'))
    svc = Service.query.get_or_404(service_id)
    svc.isActive = True
    db.session.commit()
    flash('Service reactivated.', 'success')
    return redirect(url_for('business.services'))


#availability
@business.route('/availability')
def availability():
    admin = _require_admin()
    if not admin:
        flash('Administrator access required.', 'error')
        return redirect(url_for('business.dashboard'))

    days         = ['Monday','Tuesday','Wednesday','Thursday',
                    'Friday','Saturday','Sunday']
    hours        = {}
    for day in days:
        slot = Availability.query.filter_by(
                   date=day, isBlocked=False).first()
        hours[day.lower()] = slot

    blocked_slots = Availability.query.filter_by(
                        isBlocked=True
                    ).order_by(Availability.date).all()

    return render_template('business/availability.html',
                           hours=hours,
                           blocked_slots=blocked_slots)


@business.route('/availability/hours', methods=['POST'])
def set_hours():
    admin = _require_admin()
    if not admin:
        return redirect(url_for('auth.login'))

    days = ['monday','tuesday','wednesday','thursday',
            'friday','saturday','sunday']
    try:
        for day in days:
            is_open = request.form.get(f'open_{day}') == 'on'
            if is_open:
                start_str = request.form.get(f'start_{day}')
                end_str   = request.form.get(f'end_{day}')
                if start_str and end_str:
                    start_t = datetime.strptime(start_str, '%H:%M').time()
                    end_t   = datetime.strptime(end_str,   '%H:%M').time()
                    admin.set_business_hours(day.capitalize(), start_t, end_t)
            else:
                # Remove hours for this day if it was previously set
                Availability.query.filter_by(
                    date=day.capitalize(), isBlocked=False
                ).delete()
                db.session.commit()
        flash('Business hours saved.', 'success')
    except Exception as e:
        flash(str(e), 'error')
    return redirect(url_for('business.availability'))


@business.route('/availability/block', methods=['POST'])
def block_slot():
    admin = _require_admin()
    if not admin:
        return redirect(url_for('auth.login'))
    try:
        raw_date  = request.form['block_date']
        avail_date = datetime.strptime(raw_date, '%Y-%m-%d').date()
        full_day  = request.form.get('full_day') == 'on'
        reason    = request.form.get('reason', '').strip() or 'Blocked by administrator'

        if full_day:
            admin.block_time_slot(avail_date, reason=reason)
        else:
            start_t = datetime.strptime(request.form['start_time'], '%H:%M').time()
            end_t   = datetime.strptime(request.form['end_time'],   '%H:%M').time()
            admin.block_time_slot(avail_date, start_t, end_t, reason)

        flash('Time slot blocked.', 'success')
    except (ValueError, KeyError) as e:
        flash(str(e), 'error')
    return redirect(url_for('business.availability'))


@business.route('/availability/<int:avail_id>/unblock', methods=['POST'])
def unblock_slot(avail_id):
    admin = _require_admin()
    if not admin:
        return redirect(url_for('auth.login'))
    slot = Availability.query.get_or_404(avail_id)
    try:
        slot.unblock()
        flash('Time slot unblocked.', 'success')
    except ValueError as e:
        flash(str(e), 'error')
    return redirect(url_for('business.availability'))


# Analytics
@business.route('/analytics')
def analytics():
    admin = _require_admin()
    if not admin:
        flash('Administrator access required.', 'error')
        return redirect(url_for('business.dashboard'))

    today       = date.today()
    period_start = request.args.get('start', today.replace(day=1).isoformat())
    period_end   = request.args.get('end',   today.isoformat())

    try:
        start_date = datetime.strptime(period_start, '%Y-%m-%d').date()
        end_date   = datetime.strptime(period_end,   '%Y-%m-%d').date()
    except ValueError:
        start_date = today.replace(day=1)
        end_date   = today

    report = AnalyticsReport(periodStart=start_date, periodEnd=end_date)
    report.generate()
    trending   = report.get_trending_services()

    # Chart data
    # Revenue by week
    rev_labels, rev_values = _revenue_by_week(start_date, end_date)

    # Bookings by status
    all_appts = Appointment.query.filter(
        Appointment.startTime >= datetime.combine(start_date, datetime.min.time()),
        Appointment.startTime <= datetime.combine(end_date,   datetime.max.time())
    ).all()
    status_counts = {'confirmed': 0, 'completed': 0, 'modified': 0, 'cancelled': 0}
    for a in all_appts:
        if a.status in status_counts:
            status_counts[a.status] += 1

    # Cancellation rate per service
    cancel_labels, cancel_values = _cancellation_by_service(all_appts)

    return render_template('business/analytics.html',
        report               = report,
        trending_services    = trending,
        period_start         = period_start,
        period_end           = period_end,
        revenue_over_time_json       = json.dumps({
            'labels': rev_labels, 'values': rev_values
        }),
        status_breakdown_json        = json.dumps({
            'labels': list(status_counts.keys()),
            'values': list(status_counts.values())
        }),
        cancellation_by_service_json = json.dumps({
            'labels': cancel_labels, 'values': cancel_values
        })
    )


@business.route('/analytics/export')
def export_analytics():
    admin = _require_admin()
    if not admin:
        return redirect(url_for('auth.login'))

    today        = date.today()
    period_start = request.args.get('start', today.replace(day=1).isoformat())
    period_end   = request.args.get('end',   today.isoformat())

    try:
        start_date = datetime.strptime(period_start, '%Y-%m-%d').date()
        end_date   = datetime.strptime(period_end,   '%Y-%m-%d').date()
    except ValueError:
        start_date = today.replace(day=1)
        end_date   = today

    report = AnalyticsReport(periodStart=start_date, periodEnd=end_date)
    report.generate()
    path = report.export_report('/tmp/clockwise_analytics.csv')
    return send_file(path, as_attachment=True,
                     download_name='clockwise_analytics.csv')


# Chart helper functions
def _revenue_by_week(start_date, end_date) -> tuple:
    """Returns (labels, values) for revenue grouped by week."""
    from app.models.service import Service
    completed = Appointment.query.filter(
        Appointment.startTime >= datetime.combine(start_date, datetime.min.time()),
        Appointment.startTime <= datetime.combine(end_date,   datetime.max.time()),
        Appointment.status    == 'completed'
    ).all()

    weeks = {}
    for appt in completed:
        week_label = appt.startTime.strftime('W%W %Y')
        svc        = Service.query.get(appt.serviceID)
        weeks[week_label] = weeks.get(week_label, 0.0) + (svc.price if svc else 0.0)

    if not weeks:
        return [], []

    sorted_weeks = sorted(weeks.items())
    return [w[0] for w in sorted_weeks], [round(w[1], 2) for w in sorted_weeks]


def _cancellation_by_service(all_appts) -> tuple:
    """Returns (labels, values) for cancellation rate per service."""
    from app.models.service import Service
    totals     = {}
    cancelled  = {}
    for appt in all_appts:
        svc = Service.query.get(appt.serviceID)
        if not svc:
            continue
        name = svc.name
        totals[name]    = totals.get(name, 0) + 1
        if appt.status == 'cancelled':
            cancelled[name] = cancelled.get(name, 0) + 1

    labels = list(totals.keys())
    values = [
        round((cancelled.get(n, 0) / totals[n]) * 100, 1)
        for n in labels
    ]
    return labels, values
