"""Local initial prototype. Run setup.py once, then run app.py."""
import hashlib
import re
import secrets
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from flask import Flask, abort, g, redirect, render_template, request, session, url_for
from db import close_db, get_db

PASSWORDS = PasswordHasher()
COOKIE = 'casino_session'


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def validate_code(value):
    value = value.strip().upper()
    if not re.fullmatch(r'[A-Z0-9_-]{1,20}', value):
        raise ValueError('ID must contain 1–20 letters, numbers, hyphens, or underscores.')
    return value


def parse_interval(start, end):
    """Use minute precision and explicit dates. Reject DST transition ambiguity."""
    result = []
    zone = ZoneInfo('America/Chicago')
    for value in (start, end):
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}', value):
            raise ValueError('Enter a full date and time for both fields.')
        try:
            dt = datetime.strptime(value, '%Y-%m-%dT%H:%M')
        except ValueError:
            raise ValueError('Enter valid dates and times.')
        first, second = dt.replace(tzinfo=zone, fold=0), dt.replace(tzinfo=zone, fold=1)
        if first.utcoffset() != second.utcoffset():
            raise ValueError('Choose a time outside the daylight-saving transition.')
        result.append(dt)
    if result[1] <= result[0]:
        raise ValueError('End must be later than start. For overnight shifts, use the next date.')
    return start, end


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    secret_path = Path(app.instance_path) / 'secret.key'
    if not secret_path.exists():
        try:
            with secret_path.open('x') as file:
                file.write(secrets.token_hex(32))
            secret_path.chmod(0o600)
        except FileExistsError:
            pass
    app.config.update(SECRET_KEY=secret_path.read_text(),
                      DATABASE=str(Path(app.instance_path) / 'casino.db'),
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
                      MAX_CONTENT_LENGTH=16384)
    if test_config:
        app.config.update(test_config)
    app.teardown_appcontext(close_db)

    @app.before_request
    def check_access():
        if request.endpoint == 'static':
            return
        g.user = None
        g.auth = None
        db = get_db()
        supplied_token = request.cookies.get(COOKIE, '')
        auth = db.execute('SELECT * FROM sessions WHERE token_hash=?',
                          (token_hash(supplied_token),)).fetchone() if supplied_token else None
        if auth:
            if time.time() - auth['last_seen'] >= 1800:
                db.execute('DELETE FROM sessions WHERE token_hash=?', (auth['token_hash'],))
                db.commit()
            else:
                g.auth = auth
                g.user = db.execute('SELECT id,username FROM users WHERE id=?',
                                    (auth['user_id'],)).fetchone()
                db.execute('UPDATE sessions SET last_seen=? WHERE token_hash=?',
                           (time.time(), auth['token_hash']))
                db.commit()
        if request.endpoint != 'login' and g.user is None:
            return redirect(url_for('login'))
        if 'csrf' not in session:
            session['csrf'] = secrets.token_urlsafe(32)
        g.csrf = g.auth['csrf'] if g.auth else session['csrf']
        if request.method == 'POST':
            if not secrets.compare_digest(request.form.get('csrf', ''), g.csrf):
                abort(400, description='Form expired. Reload the page and try again.')

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Cache-Control'] = 'no-store'
        return response

    @app.errorhandler(sqlite3.Error)
    def database_error(error):
        get_db().rollback()
        return render_template('error.html', message='The database is busy or unavailable. Please retry.'), 503

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        error = None
        if request.method == 'POST':
            db = get_db()
            user = db.execute('SELECT * FROM users WHERE username=?',
                              (request.form.get('username', '').strip().lower(),)).fetchone()
            valid = False
            if user:
                try:
                    valid = PASSWORDS.verify(user['password_hash'], request.form.get('password', ''))
                except (VerificationError, InvalidHashError):
                    pass
            if valid:
                raw = secrets.token_urlsafe(32)
                if g.auth:
                    db.execute('DELETE FROM sessions WHERE token_hash=?', (g.auth['token_hash'],))
                db.execute('INSERT INTO sessions VALUES (?,?,?,?)',
                           (token_hash(raw), user['id'], time.time(), secrets.token_urlsafe(32)))
                db.commit()
                session.clear()
                response = redirect(url_for('home'))
                response.set_cookie(COOKIE, raw, httponly=True, samesite='Lax', secure=request.is_secure)
                return response
            error = 'Invalid username or password.'
        return render_template('login.html', error=error), (400 if error else 200)

    @app.post('/logout')
    def logout():
        db = get_db()
        db.execute('DELETE FROM sessions WHERE token_hash=?', (g.auth['token_hash'],))
        db.commit()
        session.clear()
        response = redirect(url_for('login'))
        response.delete_cookie(COOKIE)
        return response

    @app.get('/')
    def home():
        return render_template('home.html')

    @app.route('/dealers', methods=['GET', 'POST'])
    def dealers():
        db = get_db()
        error = None
        edit = None
        if request.method == 'POST':
            try:
                db.execute('BEGIN IMMEDIATE')
                code = validate_code(request.form.get('code', ''))
                name = request.form.get('name', '').strip()
                active = request.form.get('active', '')
                if not 1 <= len(name) <= 100 or active not in ('0', '1'):
                    raise ValueError('Enter a name of 1–100 characters and a valid status.')
                record_id = request.form.get('id')
                if record_id:
                    old = db.execute('SELECT * FROM dealers WHERE id=?', (record_id,)).fetchone()
                    if not old or old['code'] != code:
                        raise ValueError('Dealer not found or ID changed. Reload the page.')
                    now = datetime.now(ZoneInfo('America/Chicago')).strftime('%Y-%m-%dT%H:%M')
                    if active == '0' and db.execute('SELECT 1 FROM shifts WHERE dealer_id=? AND end_at>?',
                                                   (record_id, now)).fetchone():
                        raise ValueError('Delete ongoing or future shifts before deactivating this dealer.')
                    db.execute('UPDATE dealers SET name=?,active=? WHERE id=?', (name, int(active), record_id))
                else:
                    db.execute('INSERT INTO dealers(code,name,active) VALUES (?,?,?)', (code,name,int(active)))
                db.commit()
                return redirect(url_for('dealers'))
            except (ValueError, sqlite3.IntegrityError) as exc:
                db.rollback()
                error = str(exc) if isinstance(exc, ValueError) else 'That dealer ID already exists.'
                edit = dict(request.form)
        elif request.args.get('edit'):
            edit = db.execute('SELECT * FROM dealers WHERE id=?', (request.args['edit'],)).fetchone()
            if not edit:
                abort(404)
        return render_template('dealers.html', rows=db.execute('SELECT * FROM dealers ORDER BY code'),
                               edit=edit, error=error), (400 if error else 200)

    @app.route('/tables', methods=['GET','POST'])
    def tables():
        db = get_db()
        error, edit = None, None
        if request.method == 'POST':
            try:
                code = validate_code(request.form.get('code',''))
                game = request.form.get('game_id','')
                status = request.form.get('status','')
                if status not in ('open','closed') or not db.execute('SELECT 1 FROM games WHERE id=?',(game,)).fetchone():
                    raise ValueError('Choose a valid game and table status.')
                record_id = request.form.get('id')
                if record_id:
                    old = db.execute('SELECT * FROM gaming_tables WHERE id=?',(record_id,)).fetchone()
                    if not old or old['code'] != code:
                        raise ValueError('Table not found or ID changed. Reload the page.')
                    db.execute('UPDATE gaming_tables SET game_id=?,status=? WHERE id=?',(game,status,record_id))
                else:
                    db.execute('INSERT INTO gaming_tables(code,game_id,status) VALUES (?,?,?)',(code,game,status))
                db.commit()
                return redirect(url_for('tables'))
            except (ValueError, sqlite3.IntegrityError) as exc:
                db.rollback()
                error = str(exc) if isinstance(exc,ValueError) else 'That table ID already exists.'
                edit = dict(request.form)
        elif request.args.get('edit'):
            edit = db.execute('SELECT * FROM gaming_tables WHERE id=?',(request.args['edit'],)).fetchone()
            if not edit:
                abort(404)
        rows=db.execute('SELECT t.*,g.name AS game FROM gaming_tables t JOIN games g ON t.game_id=g.id ORDER BY code')
        return render_template('tables.html',rows=rows,games=db.execute('SELECT * FROM games'),edit=edit,error=error), (400 if error else 200)

    @app.route('/qualifications',methods=['GET','POST'])
    def qualifications():
        db=get_db()
        error=None
        if request.method == 'POST':
            dealer, game = request.form.get('dealer_id',''), request.form.get('game_id','')
            action=request.form.get('action','')
            try:
                if not db.execute('SELECT 1 FROM dealers WHERE id=?',(dealer,)).fetchone() or not db.execute('SELECT 1 FROM games WHERE id=?',(game,)).fetchone():
                    raise ValueError('Select an existing dealer and game.')
                if action == 'add':
                    db.execute('INSERT INTO qualifications VALUES (?,?)',(dealer,game))
                elif action == 'remove':
                    db.execute('DELETE FROM qualifications WHERE dealer_id=? AND game_id=?',(dealer,game))
                else:
                    raise ValueError('Select Add or Remove.')
                db.commit()
                return redirect(url_for('qualifications'))
            except (ValueError,sqlite3.IntegrityError) as exc:
                db.rollback()
                error=str(exc) if isinstance(exc,ValueError) else 'That qualification already exists.'
        rows=db.execute('SELECT q.*,d.name,d.code,g.name AS game FROM qualifications q JOIN dealers d ON d.id=q.dealer_id JOIN games g ON g.id=q.game_id ORDER BY d.code,g.name')
        return render_template('qualifications.html',rows=rows,dealers=db.execute('SELECT * FROM dealers ORDER BY code'),games=db.execute('SELECT * FROM games'),error=error), (400 if error else 200)

    @app.route('/shifts',methods=['GET','POST'])
    def shifts():
        db=get_db()
        error=None
        if request.method == 'POST':
            try:
                db.execute('BEGIN IMMEDIATE')
                if request.form.get('action') == 'delete':
                    if not db.execute('SELECT 1 FROM shifts WHERE id=?',(request.form.get('id',''),)).fetchone():
                        raise ValueError('Shift not found.')
                    db.execute('DELETE FROM shifts WHERE id=?',(request.form['id'],))
                else:
                    dealer=request.form.get('dealer_id','')
                    if not db.execute('SELECT 1 FROM dealers WHERE id=? AND active=1',(dealer,)).fetchone():
                        raise ValueError('Choose an active dealer.')
                    start,end=parse_interval(request.form.get('start_at',''),request.form.get('end_at',''))
                    conflict=db.execute('SELECT 1 FROM shifts WHERE dealer_id=? AND start_at < ? AND end_at > ?',
                                        (dealer,end,start)).fetchone()
                    if conflict:
                        raise ValueError('This dealer already has a shift during that time.')
                    db.execute('INSERT INTO shifts(dealer_id,start_at,end_at) VALUES (?,?,?)',(dealer,start,end))
                db.commit()
                return redirect(url_for('shifts'))
            except (ValueError,sqlite3.IntegrityError) as exc:
                db.rollback()
                error=str(exc) if isinstance(exc,ValueError) else 'Invalid shift. Please check the fields.'
        rows=db.execute('SELECT s.*,d.name,d.code FROM shifts s JOIN dealers d ON d.id=s.dealer_id ORDER BY start_at,d.code')
        return render_template('shifts.html',rows=rows,dealers=db.execute('SELECT * FROM dealers WHERE active=1 ORDER BY code'),error=error), (400 if error else 200)
    return app


if __name__ == '__main__':
    if not (Path(__file__).parent/'instance'/'casino.db').exists():
        raise SystemExit('Run python setup.py first to create your account and database.')
    create_app().run(host='127.0.0.1',port=5000,debug=False)
