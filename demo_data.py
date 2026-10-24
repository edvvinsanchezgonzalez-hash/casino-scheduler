"""Add fictional demo records on 2030-10-24; never overwrite existing records."""
from app import create_app
from db import get_db,init_db
app=create_app()
with app.app_context():
    init_db();db=get_db()
    codes=['DEMO_V','DEMO_R','DEMO_U']
    if db.execute("SELECT 1 FROM dealers WHERE code IN (?,?,?)",codes).fetchone() or db.execute("SELECT 1 FROM gaming_tables WHERE code='DEMO_TRI'").fetchone():
        raise SystemExit('Demo records already exist. No demo records changed. Open Daily schedule for 2030-10-24.')
    db.execute('BEGIN IMMEDIATE')
    ids=[]
    game=db.execute("SELECT id FROM games WHERE name='Blackjack'").fetchone()[0]
    for code,name in zip(codes,['Victor Demo','Riley Demo','Jordan Demo']):
        did=db.execute('INSERT INTO dealers(code,name,active) VALUES (?,?,1)',(code,name)).lastrowid;ids.append(did)
        db.execute('INSERT INTO shifts(dealer_id,start_at,end_at) VALUES (?,?,?)',(did,'2030-10-24T09:00','2030-10-24T17:00'))
    for did in ids[:2]:db.execute('INSERT INTO qualifications VALUES (?,?)',(did,game))
    tid=db.execute("INSERT INTO gaming_tables(code,game_id,status) VALUES ('DEMO_TRI',?,'open')",(game,)).lastrowid
    for start,end in [('09:00','12:00'),('12:30','17:00')]:
        db.execute('INSERT INTO assignments(dealer_id,table_id,start_at,end_at) VALUES (?,?,?,?)',(ids[0],tid,'2030-10-24T'+start,'2030-10-24T'+end))
    db.execute('INSERT INTO breaks(dealer_id,start_at,end_at) VALUES (?,?,?)',(ids[0],'2030-10-24T12:00','2030-10-24T12:30'))
    db.commit()
print('Demo ready for October 24, 2030. DEMO_TRI has a deliberate 12:00–12:30 coverage gap.')
print('Victor Demo and Riley Demo know Blackjack. Jordan Demo is deliberately unqualified.')
