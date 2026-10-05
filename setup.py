"""Create the database and scheduler account without hardcoded credentials."""
from getpass import getpass
import re
from pathlib import Path
from app import create_app, PASSWORDS
from db import get_db, init_db


def main():
    app = create_app()
    with app.app_context():
        init_db()
        db = get_db()
        if db.execute('SELECT 1 FROM users').fetchone():
            print('An account already exists. Run python app.py to open the application.')
            return
        username = input('Choose a username (3–50 letters/numbers/underscores): ').strip().lower()
        if not re.fullmatch(r'[a-z0-9_]{3,50}', username):
            raise SystemExit('Invalid username. Run setup.py again.')
        password = getpass('Choose a password (at least 12 characters; typing stays hidden): ')
        if len(password) < 12 or len(password) > 128 or password != getpass('Confirm password: '):
            raise SystemExit('Passwords must match and contain 12–128 characters. Run setup.py again.')
        db.execute('INSERT INTO users(username,password_hash) VALUES (?,?)',
                   (username, PASSWORDS.hash(password)))
        db.commit()
        Path(app.config['DATABASE']).chmod(0o600)
        print('Account created. Run python app.py, then open http://127.0.0.1:5000.')


if __name__ == '__main__':
    main()
