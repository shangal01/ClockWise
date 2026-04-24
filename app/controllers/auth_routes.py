import secrets
from datetime import datetime, timedelta
from flask import (Blueprint, render_template, request,
                   redirect, url_for, flash, session)
from flask_mail import Message
from app import db, mail
from app.models.user   import User
from app.models.client import Client

auth = Blueprint('auth', __name__)


# Stores { token: { 'email': str, 'expires': datetime } }
_reset_tokens = {}



def _redirect_by_role():
    """Redirect to the correct dashboard based on session role."""
    role = session.get('role')
    if role == 'client':
        return redirect(url_for('client.dashboard'))
    if role in ('staff', 'administrator'):
        return redirect(url_for('business.dashboard'))
    return redirect(url_for('auth.login'))


# Landing page
@auth.route('/')
def index():
    if session.get('userID'):
        return _redirect_by_role()
    return render_template('index.html')


# Login
@auth.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('userID'):
        return _redirect_by_role()

    if request.method == 'POST':
        email    = request.form.get('email',    '').strip()
        password = request.form.get('password', '').strip()

        if not email or not password:
            flash('Please enter your email and password.', 'error')
            return render_template('login.html')

        user = User.query.filter_by(email=email).first()
        if user and user.login(email, password):
            flash('Welcome back!', 'success')
            return _redirect_by_role()
        else:
            flash('Invalid email or password.', 'error')

    return render_template('login.html')


# Logout
@auth.route('/logout')
def logout():
    session.clear()
    flash('You have been signed out.', 'info')
    return redirect(url_for('auth.login'))


# Register (client)
@auth.route('/register', methods=['GET', 'POST'])
def register():
    if session.get('userID'):
        return _redirect_by_role()

    if request.method == 'POST':
        email    = request.form.get('email',            '').strip()
        password = request.form.get('password',         '').strip()
        confirm  = request.form.get('confirm_password', '').strip()
        phone    = request.form.get('phone',            '').strip()
        comm     = request.form.get('comm_pref', 'email').strip()

        if not email or not password or not phone:
            flash('All fields are required.', 'error')
            return render_template('register.html')

        if password != confirm:
            flash('Passwords do not match.', 'error')
            return render_template('register.html')

        if len(password) < 8:
            flash('Password must be at least 8 characters.', 'error')
            return render_template('register.html')

        if User.query.filter_by(email=email).first():
            flash('An account with that email already exists.', 'error')
            return render_template('register.html')

        try:
            client = Client(
                email    = email,
                password = password,
                phone    = phone,
                commPref = comm
            )
            db.session.add(client)
            db.session.flush()
            client.clientID = client.userID
            db.session.commit()
            flash('Account created! Please sign in.', 'success')
            return redirect(url_for('auth.login'))
        except ValueError as e:
            flash(str(e), 'error')
        except Exception:
            db.session.rollback()
            flash('Something went wrong. Please try again.', 'error')

    return render_template('register.html')


# Forgot Password
@auth.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()

        # Always show the same message whether the email exists or not.
        flash('If that email is registered, a reset link has been sent.', 'info')

        user = User.query.filter_by(email=email).first()
        if user:
            # Generate a secure random token
            token   = secrets.token_urlsafe(32)
            expires = datetime.now() + timedelta(hours=1)

        
            _reset_tokens[token] = {
                'email'  : email,
                'expires': expires
            }

        
            reset_url = url_for('auth.reset_password',
                                token=token, _external=True)

        
            try:
                msg = Message(
                    subject    = 'ClockWise — Password Reset Request',
                    recipients = [email],
                    body       = (
                        f'Hello,\n\n'
                        f'You requested a password reset for your ClockWise account.\n\n'
                        f'Click the link below to reset your password. '
                        f'This link expires in 1 hour.\n\n'
                        f'{reset_url}\n\n'
                        f'If you did not request this, you can safely ignore this email.\n\n'
                        f'Thank you,\nClockWise'
                    )
                )
                mail.send(msg)
            except Exception:
                
                pass

        return redirect(url_for('auth.login'))

    return render_template('forgot_password.html')


# Reset Password
@auth.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """
    Validates the reset token and allows the user to set a new password.
    Tokens expire after 1 hour.
    """
    token_data = _reset_tokens.get(token)

    # Check the token exists
    if not token_data or datetime.now() > token_data['expires']:
        flash('This reset link is invalid or has expired. Please request a new one.', 'error')
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        new_password = request.form.get('new_password',     '').strip()
        confirm      = request.form.get('confirm_password', '').strip()

        if len(new_password) < 8:
            flash('Password must be at least 8 characters.', 'error')
            return render_template('reset_password.html', token=token)

        if new_password != confirm:
            flash('Passwords do not match.', 'error')
            return render_template('reset_password.html', token=token)

        user = User.query.filter_by(email=token_data['email']).first()
        if user is None:
            flash('Account not found.', 'error')
            return redirect(url_for('auth.login'))

        try:
            user.reset_password(new_password)
            # Delete the token so it cant be used again
            del _reset_tokens[token]
            flash('Your password has been reset. Please sign in.', 'success')
            return redirect(url_for('auth.login'))
        except ValueError as e:
            flash(str(e), 'error')

    return render_template('reset_password.html', token=token)
