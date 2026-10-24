"""Add MVP tables without deleting records; first create a consistent SQLite backup."""
from datetime import datetime
from pathlib import Path
import sqlite3
from app import create_app
from db import init_db

app=create_app()
path=Path(app.config['DATABASE'])
if path.exists():
    backup=path.with_name('backup_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.db')
    with sqlite3.connect(path) as source, sqlite3.connect(backup) as target:
        source.backup(target)
    print('Backup saved:',backup.name)
with app.app_context():init_db()
print('MVP schema is ready. Existing accounts and records were preserved.')
