"""One SQLite connection per request; data is kept outside public/static files."""
import sqlite3
from pathlib import Path
from flask import current_app, g


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(current_app.config['DATABASE'], timeout=1)
        g.db.row_factory = sqlite3.Row
        g.db.create_function('current_actor', 0, lambda: str(g.user['id']) if getattr(g, 'user', None) else 'setup')
        g.db.execute('PRAGMA foreign_keys = ON')
    return g.db


def close_db(error=None):
    connection = g.pop('db', None)
    if connection is not None:
        connection.close()


def init_db():
    db = get_db()
    db.executescript(Path(__file__).with_name('schema.sql').read_text())
    db.executemany('INSERT OR IGNORE INTO games(name) VALUES (?)',
                   [(name,) for name in ['Blackjack', 'Roulette', 'Ultimate Texas Hold Em']])
    db.commit()
