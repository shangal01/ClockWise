from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask import session
from app import db, mail
from flask_mail import Message


class User(db.Model):
    __tablename__ = 'User'

    userID       = db.Column(db.Integer,     primary_key=True, autoincrement=True)
    passwordHash = db.Column(db.String(255), nullable=False)
    email        = db.Column(db.String(100), nullable=False, unique=True)
    role         = db.Column(db.String(20),  nullable=False)

    def __init__(self, email: str, password: str, role: str):
        self.__email        = email
        self.__passwordHash = generate_password_hash(password)
        self.__role         = role
        
        self.email        = email
        self.passwordHash = self.__passwordHash
        self.role         = role

    # getters
    @property
    def email_val(self):
        return self.email

    @property
    def role_val(self):
        return self.role

    # setters
    @email_val.setter
    def email_val(self, value: str):
        if '@' in value and '.' in value:
            self.email = value
        else:
            raise ValueError('Invalid email address')

    @role_val.setter
    def role_val(self, value: str):
        allowed = ['client', 'staff', 'administrator']
        if value in allowed:
            self.role = value
        else:
            raise ValueError(f'Role must be one of {allowed}')

    # methods
    def login(self, email: str, password: str) -> bool:
        """
        Looks up user by email and verifies password hash.
        Stores userID, role, and email in Flask session on success.
        """
        user = User.query.filter_by(email=email).first()
        if user is None:
            return False
        if not check_password_hash(user.passwordHash, password):
            return False
        session.permanent = True
        session['userID'] = user.userID
        session['role']   = user.role
        session['email']  = user.email
        return True

    def logout(self):
        """Clears the Flask session."""
        session.clear()

    def reset_password(self, new_password: str):
        """
        Hashes new_password and saves to database.
        Raises ValueError if password is fewer than 8 characters.
        """
        if len(new_password) < 8:
            raise ValueError('Password must be at least 8 characters')
        self.passwordHash = generate_password_hash(new_password)
        db.session.commit()

    def update_profile(self, new_email: str = None):
        """Updates email if provided and commits to database."""
        if new_email:
            self.email_val = new_email
        db.session.commit()
