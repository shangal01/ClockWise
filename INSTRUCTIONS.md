# ClockWise — Setup & Run Instructions
**SWE 6623 — Shannon Gallardo**

---

## What Has Been Completed

### Architecture
- MVC pattern using Flask (Controller), MySQL (Model), HTML/CSS/JS (View)
- Full project folder structure matching the System Design Document

### Models
- `User` — base class, login/logout/password hashing
- `Client` — inherits User, book/cancel/modify appointments, view history
- `BusinessUser` — inherits User, manage appointments, add client notes
- `Administrator` — inherits BusinessUser, manage services, hours, analytics
- `Appointment` — conflict detection, create/cancel/modify, notifications
- `Service` — get details, update, soft deactivate
- `Availability` — block/unblock time slots, is_available check
- `Notification` — send via Gmail SMTP, schedule 24hr reminders, log
- `AnalyticsReport` — generate, trending services, CSV export
- `CustomerPreference` — update, get preferences

### Controllers
- `auth_routes.py` — login, logout, register, forgot password
- `client_routes.py` — dashboard, appointments, booking, profile, preferences
- `business_routes.py` — dashboard, appointments, customers, services, availability, analytics

### Views
- Shared: base, index, login, register, forgot password, appointment detail, 404, 403
- Client portal: dashboard, appointments, book, modify, services, profile
- Business portal: dashboard, appointments, appointment form, customers, customer profile, services, availability, analytics

### Static Files
- `static/css/main.css` — full design system (ink + cream + gold palette, DM Serif Display + DM Sans)
- `static/js/main.js` — flash dismiss, nav highlight, form focus
- `static/js/forms.js` — password validation, end-time calc, modal helpers, client search, service card selection
- `static/js/calendar.js` — FullCalendar init helpers, time slot rendering
- `static/js/charts.js` — Chart.js revenue, status, and cancellation charts

### Database
- `database/schema.sql` — complete MySQL schema for all 10 tables
- `database/seed.sql` — sample services, business hours, and test accounts
- `database/seed_passwords.py` — sets correct password hashes on seed accounts

---

## Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Python | 3.10+ | `python --version` to check |
| MySQL | 8.0+ | Must be running locally |
| pip | latest | `pip install --upgrade pip` |

---

## Setup Steps

### 1. Clone or unzip the project

```
cd clockwise
```

### 2. Create a Python virtual environment

```bash
python -m venv venv

# Mac / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in:

```
SECRET_KEY=any-long-random-string
DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost/clockwise
DB_PASS=YOUR_PASSWORD
MAIL_USERNAME=yourgmail@gmail.com
MAIL_PASSWORD=your-16-char-app-password
```

> **Gmail App Password**: Go to myaccount.google.com → Security → 2-Step Verification → App Passwords. Generate one for "Mail". Use that 16-character code as MAIL_PASSWORD.

### 5. Create the database

Open MySQL and run:

```bash
mysql -u root -p < database/schema.sql
```

### 6. Load test data

```bash
mysql -u root -p clockwise < database/seed.sql
```

### 7. Set correct password hashes on seed accounts

```bash
python database/seed_passwords.py
```

### 8. Load environment variables

```bash
# Mac / Linux
export $(cat .env | xargs)

# Windows PowerShell
Get-Content .env | ForEach-Object {
    $name, $value = $_.split('=')
    Set-Item -Path "env:$name" -Value $value
}
```

### 9. Run the application

```bash
python run.py
```

Open your browser and go to: **http://localhost:5000**

---

## Test Accounts

| Role | Email | Password |
|------|-------|----------|
| Client | client@clockwise.com | Client1234! |
| Staff | staff@clockwise.com | Staff1234! |
| Administrator | admin@clockwise.com | Admin1234! |

---

## Project Structure

```
clockwise/
├── run.py                          # Entry point
├── config.py                       # Flask configuration
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variable template
├── .gitignore
│
├── app/
│   ├── __init__.py                 # App factory, registers blueprints
│   ├── models/
│   │   ├── user.py                 # User base class
│   │   ├── client.py               # Client (inherits User)
│   │   ├── business_user.py        # BusinessUser (inherits User)
│   │   ├── administrator.py        # Administrator (inherits BusinessUser)
│   │   ├── appointment.py          # Appointment
│   │   ├── service.py              # Service
│   │   ├── availability.py         # Availability
│   │   ├── notification.py         # Notification
│   │   ├── analytics.py            # AnalyticsReport
│   │   └── preference.py           # CustomerPreference
│   └── controllers/
│       ├── auth_routes.py          # /login /logout /register
│       ├── client_routes.py        # /client/*
│       └── business_routes.py      # /business/*
│
├── templates/
│   ├── base.html                   # Shared nav, flash messages, head/foot
│   ├── index.html                  # Landing page
│   ├── login.html
│   ├── register.html
│   ├── forgot_password.html
│   ├── appointment_detail.html     # Shared by client + business
│   ├── 404.html
│   ├── 403.html
│   ├── client/
│   │   ├── dashboard.html
│   │   ├── appointments.html
│   │   ├── book.html               # FullCalendar booking page
│   │   ├── modify_appointment.html
│   │   ├── services.html
│   │   └── profile.html
│   └── business/
│       ├── dashboard.html
│       ├── appointments.html       # FullCalendar weekly view
│       ├── appointment_form.html
│       ├── customers.html
│       ├── customer_profile.html
│       ├── services.html
│       ├── availability.html
│       └── analytics.html          # Chart.js charts
│
├── static/
│   ├── css/main.css                # Full design system
│   └── js/
│       ├── main.js                 # Shared page behavior
│       ├── forms.js                # Form validation + dynamic behavior
│       ├── calendar.js             # FullCalendar helpers
│       └── charts.js               # Chart.js chart renderers
│
└── database/
    ├── schema.sql                  # Create all tables
    ├── seed.sql                    # Test data
    └── seed_passwords.py           # Hash passwords for seed accounts
```

---

## What Is Not Yet Finished

- **Forgot password email**: The route accepts the form and shows a success message, but the actual token generation and reset email are marked as TODO in `auth_routes.py`
- **Background job for reminders**: `Notification.schedule()` saves a record with the scheduled send time, but a scheduler (e.g. APScheduler or Celery) is needed to pick up and send those records automatically
- **Staff assignment**: Currently the booking route assigns the first available staff member; a full implementation would let clients choose or auto-assign based on availability
- **Pagination**: The appointments and customers lists load all records; pagination should be added once data volume grows

---

## Requirements Satisfied

| Requirement | Status |
|-------------|--------|
| FR1 — Client Registration & Auth | Done |
| FR2 — Services Provided | Done |
| FR3 — Appointment Booking | Done |
| FR4 — Client Appointment Management | Done |
| FR5 — Client Updates | Done |
| FR6 — Notifications | Done (send + schedule) |
| FR7 — Business User Auth | Done |
| FR8 — Business Appointment Management | Done |
| FR9 — Availability Management | Done |
| FR10 — Service Management | Done (soft delete) |
| FR11 — Database Management | Done |
| FR12 — Analytics & Reporting | Done (charts + CSV export) |
| NFR4 — Security (password hashing, session timeout) | Done |
| NFR3 — Usability (booking in ~4 steps) | Done |
| NFR5 — Performance (separated layers) | Done |
