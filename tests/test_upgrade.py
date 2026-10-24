"""Migration preserves existing account and scheduling records."""
import sqlite3
from pathlib import Path
from app import create_app
from db import init_db, get_db


def test_upgrade_preserves_initial_records_and_is_repeatable(tmp_path):
    path=tmp_path/'old.db'
    schema=(Path(__file__).parents[1]/'schema.sql').read_text()
    with sqlite3.connect(path) as db:
        db.executescript(schema.split('CREATE TABLE IF NOT EXISTS assignments')[0])
        db.execute("INSERT INTO users VALUES (1,'existing','existing-hash')")
        db.execute("INSERT INTO dealers VALUES (1,'D001','Victor',1)")
        db.execute("INSERT INTO games VALUES (1,'Blackjack')")
        db.execute("INSERT INTO gaming_tables VALUES (1,'TRI01',1,'open')")
        db.execute("INSERT INTO qualifications VALUES (1,1)")
        db.execute("INSERT INTO shifts VALUES (1,1,'2030-10-24T09:00','2030-10-24T17:00')")
    app=create_app({'TESTING':True,'DATABASE':str(path)})
    with app.app_context():
        init_db();init_db();db=get_db()
        assert db.execute('SELECT password_hash FROM users').fetchone()[0]=='existing-hash'
        assert db.execute('SELECT name FROM dealers').fetchone()[0]=='Victor'
        assert db.execute('SELECT code FROM gaming_tables').fetchone()[0]=='TRI01'
        assert db.execute('SELECT COUNT(*) FROM qualifications').fetchone()[0]==1
        assert db.execute('SELECT COUNT(*) FROM shifts').fetchone()[0]==1
        for table in ('assignments','breaks','audit_events'):
            assert db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]==0
