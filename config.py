import os


class Config:
    # Core Flask
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-change-in-production')

    #Database
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'mysql+pymysql://root:password@localhost/clockwise'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False


    # Session expires after 1 hour of inactivity (NFR4)
    PERMANENT_SESSION_LIFETIME = 3600

    # Email / Gmail SMTP (FR6)
    MAIL_SERVER   = 'smtp.gmail.com'
    MAIL_PORT     = 587
    MAIL_USE_TLS  = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_USERNAME', 'noreply@clockwise.com')
