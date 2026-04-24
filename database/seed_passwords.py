"""
seed_passwords.py
Run this ONCE after loading seed.sql to replace the placeholder
password hashes with werkzeug hashes.

Usage:
    cd clockwise
    python database/seed_passwords.py
"""

from werkzeug.security import generate_password_hash
import pymysql
import sys
import os

# Database connection
# Adjust to match local MySQL setup
DB_HOST = os.environ.get('DB_HOST', 'localhost')
DB_USER = os.environ.get('DB_USER', 'root')
DB_PASS = os.environ.get('DB_PASS', 'password')
DB_NAME = os.environ.get('DB_NAME', 'clockwise')

# Accounts to seed
ACCOUNTS = [
    {'email': 'admin@clockwise.com',  'password': 'Admin1234!'},
    {'email': 'staff@clockwise.com',  'password': 'Staff1234!'},
    {'email': 'client@clockwise.com', 'password': 'Client1234!'},
]

def main():
    try:
        conn = pymysql.connect(
            host=DB_HOST, user=DB_USER,
            password=DB_PASS, database=DB_NAME
        )
        cursor = conn.cursor()

        for account in ACCOUNTS:
            hashed = generate_password_hash(account['password'])
            cursor.execute(
                'UPDATE User SET passwordHash = %s WHERE email = %s',
                (hashed, account['email'])
            )
            print(f"  Updated password for {account['email']}")

        conn.commit()
        cursor.close()
        conn.close()
        print('\nDone. All seed passwords have been hashed and saved.')

    except pymysql.Error as e:
        print(f'Database error: {e}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
