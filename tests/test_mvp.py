from concurrent.futures import ThreadPoolExecutor
import pytest
from test_app import app,login,post,dealer,shift,count,csrf
from db import get_db
from scheduling import coverage_gaps

@pytest.fixture
def ready(app):
    c=login(app)
    for i in range(1,4):
        dealer(c,code=f'D00{i}',name=f'Dealer {i}')
        shift(c,dealer_id=str(i))
    for i in (1,2):post(c,'/qualifications',dealer_id=str(i),game_id='1',action='add')
    post(c,'/tables',code='TRI01',game_id='1',status='open')
    post(c,'/tables',code='BJ02',game_id='1',status='open')
    return c

def assignment(c,**extra):
    data=dict(dealer_id='1',table_id='1',start_at='2030-10-04T09:00',end_at='2030-10-04T12:00')
    data.update(extra);return post(c,'/assignments',**data)

def brk(c,**extra):
    data=dict(dealer_id='1',start_at='2030-10-04T12:00',end_at='2030-10-04T12:30')
    data.update(extra);return post(c,'/breaks',**data)

def test_valid_assignment_edit_and_delete(app,ready):
    c=ready
    assert assignment(c).status_code==302
    assert c.get('/assignments?edit=1').status_code==200
    assert assignment(c,id='1',end_at='2030-10-04T11:00').status_code==302
    assert post(c,'/assignments',id='1',action='delete').status_code==302
    assert count(app,'assignments')==0

@pytest.mark.parametrize('data,message',[
 ({'dealer_id':'3'},b'not qualified'),
 ({'start_at':'2030-10-04T08:00'},b'fit inside one shift'),
 ({'end_at':'2030-10-04T18:00'},b'fit inside one shift'),
 ({'end_at':'2030-10-04T09:00'},b'End must'),
 ({'table_id':'999'},b'open table'),
 ({'dealer_id':'999'},b'active dealer')])
def test_assignment_invalid(ready,data,message):
    r=assignment(ready,**data);assert r.status_code==400 and message in r.data

@pytest.mark.parametrize('change',[{'dealer_id':'2'},{'table_id':'2'}])
def test_double_booking(app,ready,change):
    assignment(ready);assert assignment(ready,**change).status_code==400
    assert count(app,'assignments')==1

def test_adjacent_assignments(ready):
    assignment(ready)
    assert assignment(ready,start_at='2030-10-04T12:00',end_at='2030-10-04T13:00').status_code==302

def test_break_and_relief_workflow(ready):
    c=ready;assignment(c)
    assert brk(c).status_code==302
    assert assignment(c,start_at='2030-10-04T12:00',end_at='2030-10-04T12:30').status_code==400
    assert assignment(c,dealer_id='2',start_at='2030-10-04T12:00',end_at='2030-10-04T12:30').status_code==302
    assert assignment(c,start_at='2030-10-04T12:30',end_at='2030-10-04T17:00').status_code==302
    page=c.get('/schedule?date=2030-10-04&table=1').data
    assert b'No coverage gaps' in page

def test_break_rejects_assignments_and_other_breaks(ready):
    assignment(ready)
    assert brk(ready,start_at='2030-10-04T11:45').status_code==400
    assert brk(ready).status_code==302
    assert brk(ready).status_code==400

def test_break_outside_shift(ready):
    assert brk(ready,start_at='2030-10-04T08:00',end_at='2030-10-04T08:30').status_code==400

def test_break_edit_delete(ready):
    brk(ready)
    assert ready.get('/breaks?edit=1').status_code==200
    assert brk(ready,id='1',end_at='2030-10-04T13:00').status_code==302
    assert post(ready,'/breaks',id='1',action='delete').status_code==302

@pytest.mark.parametrize('path,data',[
 ('/shifts',dict(id='1',action='delete')),
 ('/shifts',dict(id='1',dealer_id='1',start_at='2030-10-04T10:00',end_at='2030-10-04T17:00')),
 ('/tables',dict(id='1',code='TRI01',game_id='1',status='closed')),
 ('/tables',dict(id='1',code='TRI01',game_id='2',status='open')),
 ('/qualifications',dict(dealer_id='1',game_id='1',action='remove'))])
def test_dependency_guards(ready,path,data):
    assignment(ready);assert post(ready,path,**data).status_code==400

def test_shift_edit_without_dependents(ready):
    assert ready.get('/shifts?edit=1').status_code==200
    assert post(ready,'/shifts',id='1',dealer_id='1',start_at='2030-10-04T10:00',end_at='2030-10-04T18:00').status_code==302

def test_failed_edit_preserves_old_record(app,ready):
    assignment(ready)
    assert assignment(ready,id='1',dealer_id='3').status_code==400
    with app.app_context():assert get_db().execute('SELECT dealer_id FROM assignments').fetchone()[0]==1

def test_closed_table_rejected(ready):
    post(ready,'/tables',id='1',code='TRI01',game_id='1',status='closed')
    assert assignment(ready).status_code==400

def test_gaps_and_filters(ready):
    assignment(ready)
    page=ready.get('/schedule?date=2030-10-04&table=1&dealer=2').data
    # A dealer filter must not create false coverage gaps.
    assert b'Uncovered: 2030-10-04 12:00 to 2030-10-04 17:00' in page
    assert b'No assignments match' in page
    assert b'Uncovered: 2030-10-04 09:00' in ready.get('/schedule?date=2030-10-04&table=2').data

def test_all_coverage_gaps():
    rows=[dict(start_at='10',end_at='11'),dict(start_at='12',end_at='13')]
    assert coverage_gaps(rows,'09','17')==[('09','10'),('11','12'),('13','17')]

def test_overnight_daily(ready):
    shift(ready,start='2030-10-05T21:00',end='2030-10-06T05:00')
    assert assignment(ready,start_at='2030-10-05T21:00',end_at='2030-10-06T05:00').status_code==302
    assert b'2030-10-06 05:00' in ready.get('/schedule?date=2030-10-06').data

def test_audit_and_failed_write(app,ready):
    before=count(app,'audit_events');assignment(ready)
    assert count(app,'audit_events')==before+1
    assignment(ready)
    assert count(app,'audit_events')==before+1
    assert b'scheduler' in ready.get('/activity').data

@pytest.mark.parametrize('path',['/assignments','/breaks','/schedule','/activity'])
def test_new_pages_protected(app,path):
    assert app.test_client().get(path).status_code==302

def test_concurrent_assignments(app,ready):
    clients=[login(app),login(app)];tokens=[csrf(c,'/assignments') for c in clients]
    def save(i):
        return clients[i].post('/assignments',data=dict(csrf=tokens[i],dealer_id=str(i+1),table_id='1',start_at='2030-10-04T09:00',end_at='2030-10-04T12:00')).status_code
    with ThreadPoolExecutor(max_workers=2) as ex:results=list(ex.map(save,[0,1]))
    assert sorted(results)==[302,400]
    assert count(app,'assignments')==1

def test_new_data_persists(app,ready):
    assignment(ready);brk(ready)
    from app import create_app
    restarted=create_app({'TESTING':True,'DATABASE':app.config['DATABASE'],'SECRET_KEY':'test-only-key'})
    with restarted.app_context():
        assert get_db().execute('SELECT COUNT(*) FROM assignments').fetchone()[0]==1
        assert get_db().execute('SELECT COUNT(*) FROM breaks').fetchone()[0]==1

def test_mvp_csrf(ready):
    assert ready.post('/assignments',data={}).status_code==400
    assert ready.post('/breaks',data={}).status_code==400
