"""MVP scheduling rules. Every write validates inside a SQLite write transaction."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import sqlite3
from flask import abort, render_template, request, redirect
from db import get_db
from app import parse_interval


def overlap(db, table, dealer, start, end, skip=0):
    # table is always one of the fixed internal names below, never user input.
    return db.execute(f'SELECT 1 FROM {table} WHERE dealer_id=? AND start_at<? AND end_at>? AND id<>?',
                      (dealer,end,start,skip)).fetchone()


def within_shift(db,dealer,start,end):
    return db.execute('SELECT 1 FROM shifts WHERE dealer_id=? AND start_at<=? AND end_at>=?',
                      (dealer,start,end)).fetchone()


def validate(db,kind,dealer,start,end,record_id=0,table_id=None):
    if not db.execute('SELECT 1 FROM dealers WHERE id=? AND active=1',(dealer,)).fetchone():
        raise ValueError('Choose an active dealer.')
    if kind=='shifts':
        if overlap(db,'shifts',dealer,start,end,record_id):
            raise ValueError('This dealer already has a shift during that time.')
        if record_id:
            old=db.execute('SELECT * FROM shifts WHERE id=?',(record_id,)).fetchone()
            for child in ('assignments','breaks'):
                deps=db.execute(f'SELECT * FROM {child} WHERE dealer_id=? AND start_at>=? AND end_at<=?',(old['dealer_id'],old['start_at'],old['end_at'])).fetchall()
                if any(str(dealer)!=str(old['dealer_id']) or d['start_at']<start or d['end_at']>end for d in deps):
                    raise ValueError('Move or remove dependent assignments and breaks before changing this shift.')
        return
    if not within_shift(db,dealer,start,end):
        raise ValueError('The full interval must fit inside one shift for this dealer.')
    if kind=='assignments':
        table=db.execute('SELECT * FROM gaming_tables WHERE id=?',(table_id,)).fetchone()
        if not table or table['status']!='open':
            raise ValueError('Choose an open table.')
        if not db.execute('SELECT 1 FROM qualifications WHERE dealer_id=? AND game_id=?',(dealer,table['game_id'])).fetchone():
            raise ValueError('This dealer is not qualified for the table game.')
        if overlap(db,'assignments',dealer,start,end,record_id):
            raise ValueError('This dealer already has an assignment during that time.')
        if db.execute('SELECT 1 FROM assignments WHERE table_id=? AND start_at<? AND end_at>? AND id<>?',(table_id,end,start,record_id)).fetchone():
            raise ValueError('This table already has a dealer during that time.')
        if overlap(db,'breaks',dealer,start,end):
            raise ValueError('This assignment overlaps the dealer\'s break.')
    else:
        if overlap(db,'breaks',dealer,start,end,record_id):
            raise ValueError('This dealer already has a break during that time.')
        if overlap(db,'assignments',dealer,start,end):
            raise ValueError('Shorten or split the dealer\'s assignment before adding this break.')


def coverage_gaps(rows,start,end):
    cursor=start; gaps=[]
    for row in sorted(rows,key=lambda x:x['start_at']):
        left=max(start,row['start_at']);right=min(end,row['end_at'])
        if right<=left:continue
        if left>cursor:gaps.append((cursor,left))
        cursor=max(cursor,right)
    if cursor<end:gaps.append((cursor,end))
    return gaps


def register_scheduling(app):
    def manage(kind):
        db=get_db(); error=None; edit=None
        if request.method=='POST':
            try:
                db.execute('BEGIN IMMEDIATE')
                rid=request.form.get('id','')
                old=db.execute(f'SELECT * FROM {kind} WHERE id=?',(rid,)).fetchone() if rid else None
                if rid and not old:raise ValueError('Record not found. Reload the page.')
                action=request.form.get('action','save')
                if action=='delete':
                    if not old:raise ValueError('Record not found.')
                    if kind=='shifts':
                        for child in ('assignments','breaks'):
                            if db.execute(f'SELECT 1 FROM {child} WHERE dealer_id=? AND start_at>=? AND end_at<=?',(old['dealer_id'],old['start_at'],old['end_at'])).fetchone():
                                raise ValueError('Remove dependent assignments and breaks before deleting this shift.')
                    db.execute(f'DELETE FROM {kind} WHERE id=?',(rid,))
                elif action in ('save','add'):
                    dealer=request.form.get('dealer_id',''); table=request.form.get('table_id','')
                    start,end=parse_interval(request.form.get('start_at',''),request.form.get('end_at',''))
                    validate(db,kind,dealer,start,end,rid or 0,table)
                    values=[dealer,start,end];columns='dealer_id,start_at,end_at'
                    if kind=='assignments':values.append(table);columns+=',table_id'
                    if old:
                        db.execute(f"UPDATE {kind} SET "+','.join(c+'=?' for c in columns.split(','))+' WHERE id=?',values+[rid])
                    else:
                        db.execute(f"INSERT INTO {kind}({columns}) VALUES ({','.join('?' for _ in values)})",values)
                else:raise ValueError('Choose a valid action.')
                db.commit();return redirect('/'+kind)
            except (ValueError,sqlite3.IntegrityError) as exc:
                db.rollback();error=str(exc) if isinstance(exc,ValueError) else 'Invalid record. Check your fields.'
                edit=dict(request.form) if request.form.get('action')!='delete' else None
        elif request.args.get('edit'):
            edit=db.execute(f'SELECT * FROM {kind} WHERE id=?',(request.args['edit'],)).fetchone()
            if not edit:abort(404)
            edit=dict(edit)
        extra=',t.code AS table_code,g.name AS game' if kind=='assignments' else ''
        joins=' JOIN gaming_tables t ON t.id=s.table_id JOIN games g ON g.id=t.game_id' if kind=='assignments' else ''
        rows=db.execute(f'SELECT s.*,d.name,d.code{extra} FROM {kind} s JOIN dealers d ON d.id=s.dealer_id{joins} ORDER BY start_at,d.code').fetchall()
        return render_template('manage_schedule.html',kind=kind,rows=rows,edit=edit,error=error,
            dealers=db.execute('SELECT * FROM dealers ORDER BY code').fetchall(),
            tables=db.execute('SELECT t.*,g.name AS game FROM gaming_tables t JOIN games g ON g.id=t.game_id ORDER BY code').fetchall()),(400 if error else 200)
    for kind in ('shifts','assignments','breaks'):
        app.add_url_rule('/'+kind,kind,lambda kind=kind:manage(kind),methods=['GET','POST'])

    @app.get('/schedule')
    def schedule():
        db=get_db();error=None;gaps=None
        day=request.args.get('date',datetime.now(ZoneInfo('America/Chicago')).strftime('%Y-%m-%d'))
        dealer=request.args.get('dealer','');table=request.args.get('table','')
        review_start=request.args.get('review_start','09:00');review_end=request.args.get('review_end','17:00')
        try:
            date=datetime.strptime(day,'%Y-%m-%d')
            start=date.strftime('%Y-%m-%dT00:00');end=(date+timedelta(days=1)).strftime('%Y-%m-%dT00:00')
        except ValueError:abort(400,description='Choose a valid date.')
        dealers=db.execute('SELECT * FROM dealers ORDER BY code').fetchall();tables=db.execute('SELECT * FROM gaming_tables ORDER BY code').fetchall()
        if dealer and dealer not in [str(d['id']) for d in dealers]:abort(400)
        if table and table not in [str(t['id']) for t in tables]:abort(400)
        assignments=db.execute('SELECT a.*,d.code,d.name,t.code AS table_code,g.name AS game FROM assignments a JOIN dealers d ON d.id=a.dealer_id JOIN gaming_tables t ON t.id=a.table_id JOIN games g ON g.id=t.game_id WHERE a.start_at<? AND a.end_at>? ORDER BY a.start_at,t.code',(end,start)).fetchall()
        visible=[a for a in assignments if (not dealer or str(a['dealer_id'])==dealer) and (not table or str(a['table_id'])==table)]
        relevant={a['dealer_id'] for a in visible}
        def selected(kind):
            records=db.execute(f'SELECT s.*,d.code,d.name FROM {kind} s JOIN dealers d ON d.id=s.dealer_id WHERE s.start_at<? AND s.end_at>? ORDER BY s.start_at,d.code',(end,start)).fetchall()
            return [r for r in records if (not dealer or str(r['dealer_id'])==dealer) and (not table or r['dealer_id'] in relevant)]
        if table:
            chosen=next(t for t in tables if str(t['id'])==table)
            try:
                if chosen['status']!='open':raise ValueError('Coverage review is available for open tables only.')
                rs,re=parse_interval(day+'T'+review_start,day+'T'+review_end)
                gaps=coverage_gaps([a for a in assignments if str(a['table_id'])==table],rs,re)
            except ValueError as exc:error=str(exc)
        return render_template('daily.html',day=day,dealer=dealer,table=table,dealers=dealers,tables=tables,
            assignments=visible,shifts=selected('shifts'),breaks=selected('breaks'),gaps=gaps,error=error,
            review_start=review_start,review_end=review_end),400 if error else 200

    @app.get('/activity')
    def activity():
        rows=get_db().execute('SELECT a.*,COALESCE(u.username,a.actor) AS username FROM audit_events a LEFT JOIN users u ON CAST(u.id AS TEXT)=a.actor ORDER BY a.id DESC LIMIT 200').fetchall()
        return render_template('activity.html',rows=rows)
