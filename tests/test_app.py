"""Integration tests use a fresh temporary SQLite database for each test."""
import re
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from app import create_app, PASSWORDS, COOKIE
from db import get_db, init_db


@pytest.fixture
def app(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path/'test.db'), 'SECRET_KEY':'test-only-key'})
    with app.app_context():
        init_db()
        db=get_db()
        db.execute('INSERT INTO users(username,password_hash) VALUES (?,?)',
                   ('scheduler',PASSWORDS.hash('Fictional-test-password')))
        db.commit()
    return app


def csrf(client, path='/'):
    response=client.get(path)
    return re.search(r'name="csrf" value="([^"]+)"',response.get_data(as_text=True)).group(1)


def login(app):
    client=app.test_client()
    response=client.post('/login',data={'csrf':csrf(client,'/login'),'username':'scheduler','password':'Fictional-test-password'})
    assert response.status_code == 302
    return client


def post(client,path,**data):
    data['csrf']=csrf(client,'/' if path == '/logout' else path)
    return client.post(path,data=data)


def dealer(client,code='D001',name='Alex',active='1',**extra):
    return post(client,'/dealers',code=code,name=name,active=active,**extra)


def shift(client,start='2030-10-04T09:00',end='2030-10-04T17:00',dealer_id='1'):
    return post(client,'/shifts',dealer_id=dealer_id,start_at=start,end_at=end,action='add')


def count(app,table):
    # Table names are fixed test constants, never user input.
    with app.app_context():
        return get_db().execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]


def test_protected_pages_require_login(app):
    for path in ['/','/dealers','/tables','/qualifications','/shifts']:
        assert app.test_client().get(path).status_code == 302


def test_invalid_login_and_valid_login(app):
    c=app.test_client()
    r=c.post('/login',data={'csrf':csrf(c,'/login'),'username':'scheduler','password':'wrong'})
    assert r.status_code == 400 and b'Invalid username or password' in r.data
    c=login(app)
    assert b'Start building' in c.get('/').data
    assert c.get_cookie(COOKIE).http_only


def test_csrf_rejects_changes(app):
    c=login(app)
    assert c.post('/dealers',data={'code':'D001','name':'Alex','active':'1'}).status_code == 400
    assert count(app,'dealers') == 0


def test_logout_invalidates_stolen_old_cookie(app):
    c=login(app)
    raw=c.get_cookie(COOKIE).value
    assert post(c,'/logout').status_code == 302
    other=app.test_client()
    other.set_cookie(COOKIE,raw)
    assert other.get('/').status_code == 302


def test_idle_timeout(app):
    c=login(app)
    with app.app_context():
        get_db().execute('UPDATE sessions SET last_seen=?',(time.time()-1801,))
        get_db().commit()
    assert c.get('/').status_code == 302
    assert count(app,'sessions') == 0


def test_password_is_argon2_hash(app):
    with app.app_context():
        value=get_db().execute('SELECT password_hash FROM users').fetchone()[0]
        assert value.startswith('$argon2id$') and 'Fictional-test-password' not in value


def test_dealer_add_edit_duplicate_and_normalization(app):
    c=login(app)
    assert dealer(c,code=' d001 ').status_code == 302
    assert dealer(c).status_code == 400
    assert dealer(c,id='1',name='Alex Smith').status_code == 302
    assert b'Alex Smith' in c.get('/dealers').data
    assert count(app,'dealers') == 1


def test_missing_fields_and_bad_status(app):
    c=login(app)
    assert dealer(c,name=' ').status_code == 400
    assert dealer(c,active='unknown').status_code == 400
    assert dealer(c,code='BAD ID').status_code == 400
    assert count(app,'dealers') == 0


def test_display_escapes_scripts_and_sql_stays_text(app):
    c=login(app)
    assert dealer(c,name="<script>alert(1)</script>'; DROP TABLE dealers;--").status_code == 302
    page=c.get('/dealers').data
    assert b'<script>' not in page and b'&lt;script&gt;' in page
    assert count(app,'dealers') == 1


def test_table_add_edit_and_validation(app):
    c=login(app)
    assert post(c,'/tables',code='BJ01',game_id='1',status='open').status_code == 302
    assert post(c,'/tables',code='BJ01',game_id='1',status='open').status_code == 400
    assert post(c,'/tables',id='1',code='BJ01',game_id='2',status='closed').status_code == 302
    assert b'Roulette' in c.get('/tables').data
    assert post(c,'/tables',code='X',game_id='999',status='open').status_code == 400


def test_qualifications_add_duplicate_remove(app):
    c=login(app); dealer(c)
    assert post(c,'/qualifications',dealer_id='1',game_id='1',action='add').status_code == 302
    assert post(c,'/qualifications',dealer_id='1',game_id='1',action='add').status_code == 400
    assert count(app,'qualifications') == 1
    assert post(c,'/qualifications',dealer_id='1',game_id='1',action='remove').status_code == 302
    assert count(app,'qualifications') == 0


def test_shift_overlap_rejected_back_to_back_allowed(app):
    c=login(app); dealer(c)
    assert shift(c).status_code == 302
    assert shift(c,start='2030-10-04T16:00',end='2030-10-04T18:00').status_code == 400
    assert shift(c,start='2030-10-04T17:00',end='2030-10-04T18:00').status_code == 302
    assert count(app,'shifts') == 2


def test_overnight_shift(app):
    c=login(app); dealer(c)
    assert shift(c,start='2030-10-04T21:00',end='2030-10-05T05:00').status_code == 302
    assert b'2030-10-05 05:00' in c.get('/shifts').data


def test_invalid_dates_and_reversed_interval(app):
    c=login(app); dealer(c)
    for start,end in [('bad','bad'),('2030-10-04T10:00','2030-10-04T09:00'),('2030-02-30T09:00','2030-03-01T10:00')]:
        assert shift(c,start,end).status_code == 400
    assert count(app,'shifts') == 0


def test_dst_transition_rejected(app):
    c=login(app); dealer(c)
    assert shift(c,'2026-11-01T01:30','2026-11-01T03:00').status_code == 400
    assert shift(c,'2026-03-08T02:30','2026-03-08T04:00').status_code == 400


def test_inactive_dealer_cannot_get_shift(app):
    c=login(app); dealer(c,active='0')
    assert shift(c).status_code == 400


def test_deactivate_blocked_until_future_shift_removed(app):
    c=login(app); dealer(c); shift(c)
    assert dealer(c,id='1',active='0').status_code == 400
    assert post(c,'/shifts',action='delete',id='1').status_code == 302
    assert dealer(c,id='1',active='0').status_code == 302


def test_saved_data_survives_new_application(app):
    c=login(app); dealer(c)
    restarted=create_app({'TESTING':True,'DATABASE':app.config['DATABASE'],'SECRET_KEY':'test-only-key'})
    with restarted.app_context():
        assert get_db().execute('SELECT name FROM dealers').fetchone()[0] == 'Alex'


def test_simultaneous_overlapping_shifts_save_at_most_one(app):
    c=login(app); dealer(c)
    clients=[login(app),login(app)]
    tokens=[csrf(client,'/shifts') for client in clients]
    def save(i):
        return clients[i].post('/shifts',data={'csrf':tokens[i],'dealer_id':'1','start_at':'2030-10-04T09:00','end_at':'2030-10-04T17:00'}).status_code
    with ThreadPoolExecutor(max_workers=2) as executor:
        results=list(executor.map(save,[0,1]))
    assert results.count(302) == 1 and all(s in (302,400,503) for s in results)
    assert count(app,'shifts') == 1


def test_no_public_database_download(app):
    c=login(app)
    assert c.get('/instance/casino.db').status_code == 404
    assert c.get('/static/../instance/casino.db').status_code == 404
