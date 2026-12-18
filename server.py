"""Task manager with CRUD, priorities, due dates, filters and SQLite persistence."""
from pathlib import Path
from datetime import date,timedelta
from common import *
ROOT=Path(__file__).resolve().parent
NAME='DayPlan'
NAV=[('/','My tasks'),('/?status=Completed','Completed')]
STATUSES=['Pending','In progress','Completed'];PRIORITIES=['Low','Medium','High']
def initialize(path):
    with database(path) as db:
        db.executescript("""CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,title TEXT NOT NULL,description TEXT NOT NULL DEFAULT '',priority TEXT NOT NULL CHECK(priority IN ('Low','Medium','High')),status TEXT NOT NULL CHECK(status IN ('Pending','In progress','Completed')),due_date TEXT NOT NULL DEFAULT '',created TEXT NOT NULL,updated TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);""")
        if not db.execute("SELECT 1 FROM settings WHERE key='seeded'").fetchone():
            sample=[('Revise database normalization','Review 1NF, 2NF, 3NF and BCNF.','High','Pending',(date.today()+timedelta(days=1)).isoformat()),('Finish portfolio README','Update setup instructions and feature list.','Medium','In progress',today()),('Organize class notes','Sort chapter PDFs and reference files.','Low','Completed','')]
            db.executemany('INSERT INTO tasks(title,description,priority,status,due_date,created,updated) VALUES(?,?,?,?,?,datetime("now","localtime"),datetime("now","localtime"))',sample)
            db.execute("INSERT INTO settings VALUES('seeded','yes')")
def validate(data):
    title=required(data,'title','Task title',150);description=str(data.get('description','')).strip()
    if len(description)>500:raise ValidationError('Description must be at most 500 characters.')
    priority=data.get('priority','Medium');status=data.get('status','Pending')
    if priority not in PRIORITIES or status not in STATUSES:raise ValidationError('Invalid priority or status.')
    due=iso_date(data.get('due_date'),'Due date')
    return title,description,priority,status,due
def task_query(db,q='',status='',priority=''):
    conditions=['(title LIKE ? OR description LIKE ?)'];params=['%'+q+'%','%'+q+'%']
    if status in STATUSES:conditions.append('status=?');params.append(status)
    if priority in PRIORITIES:conditions.append('priority=?');params.append(priority)
    return db.execute("SELECT * FROM tasks WHERE "+" AND ".join(conditions)+""" ORDER BY CASE WHEN status='Completed' THEN 1 ELSE 0 END, CASE WHEN due_date='' THEN 1 ELSE 0 END,due_date,CASE priority WHEN 'High' THEN 0 WHEN 'Medium' THEN 1 ELSE 2 END,id DESC""",params).fetchall()
def toggle(db,id_):
    result=db.execute("""UPDATE tasks SET status=CASE WHEN status='Completed' THEN 'Pending' ELSE 'Completed' END,updated=datetime('now','localtime') WHERE id=?""",(id_,))
    if not result.rowcount:raise ValidationError('Task not found.')
def dashboard(req,db):
    n,pending,completed,progress=db.execute("SELECT count(*),coalesce(sum(status='Pending'),0),coalesce(sum(status='Completed'),0),coalesce(sum(status='In progress'),0) FROM tasks").fetchone()
    overdue=db.execute("SELECT count(*) FROM tasks WHERE due_date!='' AND due_date<? AND status!='Completed'",(today(),)).fetchone()[0]
    percent=round(100*completed/n) if n else 0
    stats='<div class="grid4">'+stat('Total tasks',n,'All saved tasks')+stat('Pending',pending,f'{progress} in progress')+stat('Completed',completed,f'{percent}% completion rate')+stat('Overdue',overdue,'Unfinished past due')+'</div>'
    q=req.query.get('q','')[:150];status=req.query.get('status','');priority=req.query.get('priority','')
    edit_id=req.query.get('edit','');edit=db.execute('SELECT * FROM tasks WHERE id=?',(int(edit_id),)).fetchone() if edit_id.isdigit() else None
    data=edit or {'title':'','description':'','priority':'Medium','status':'Pending','due_date':''}
    fields=(f'<input type="hidden" name="id" value="{edit["id"]}">' if edit else '')+field('Task title','title',value=data['title'],placeholder='e.g. Complete assignment',extra='maxlength="150"')+textarea('Description','description',data['description'])+dropdown('Priority','priority',[(x,x) for x in PRIORITIES],data['priority'])+dropdown('Status','status',[(x,x) for x in STATUSES],data['status'])+field('Due date (optional)','due_date','date',data['due_date'],required_=False)
    task_form=card('Edit task' if edit else 'New task',form('/tasks/edit' if edit else '/tasks/add',fields,'Update task' if edit else 'Add task','form-grid single')+('<p class="field-note"><a href="/">Cancel editing</a></p>' if edit else ''),'Keep your tasks small and actionable.')
    opts=lambda vals,active,label: '<option value="">'+e(label)+'</option>'+''.join(f'<option value="{e(x)}" {"selected" if active==x else ""}>{e(x)}</option>' for x in vals)
    search=f'<form class="search-form" method="get"><input name="q" value="{e(q)}" placeholder="Find a task"><select name="status" aria-label="Filter status">{opts(STATUSES,status,"All statuses")}</select><select name="priority" aria-label="Filter priority">{opts(PRIORITIES,priority,"All priorities")}</select><button class="btn secondary">Filter</button><a class="btn secondary" href="/">Clear</a></form>'
    cards=[]
    for r in task_query(db,q,status,priority):
        done=r['status']=='Completed';status_badge=badge(r['status'],'good' if done else 'warn' if r['status']=='Pending' else 'neutral')
        due=badge('Overdue '+r['due_date'],'bad') if r['due_date'] and r['due_date']<today() and not done else e(r['due_date'] or 'No due date')
        priority_badge=badge(r['priority'],'bad' if r['priority']=='High' else 'warn' if r['priority']=='Medium' else 'neutral')
        actions=f'<div class="actions">{inline_action("/tasks/toggle",r["id"],"Reopen" if done else "Complete")}<a href="/?edit={r["id"]}" class="btn small secondary">Edit</a>{inline_action("/tasks/delete",r["id"],"Delete","Permanently delete this task?","danger")}</div>'
        cards.append(f'<article class="card task-item {"done" if done else ""}"><div><h3>{e(r["title"])}</h3><p>{e(r["description"])}</p><div class="task-meta">{status_badge}{priority_badge}<span>{due}</span></div></div>{actions}</article>')
    list_=f'<div>{search}<div class="task-list">'+(''.join(cards) if cards else '<div class="card empty">No matching tasks found.</div>')+'</div></div>'
    body=stats+f'<div class="grid2 task-layout">{list_}{task_form}</div>'
    req.render(page(NAME,'Personal task manager',NAV,'/?status=Completed' if status=='Completed' else '/','Your task board','Organize priorities, deadlines and progress.',body,req.query.get('message',''),req.query.get('error','')))
def route(req):
    if req.method=='GET':
        if req.path!='/':req.respond('Not found.',404,'text/plain; charset=utf-8');return
        with database(req.db_path) as db:dashboard(req,db)
        return
    try:
        with database(req.db_path) as db:
            if req.path=='/tasks/add':
                db.execute('INSERT INTO tasks(title,description,priority,status,due_date,created,updated) VALUES(?,?,?,?,?,datetime("now","localtime"),datetime("now","localtime"))',validate(req.data));message='Task added.'
            elif req.path=='/tasks/edit':
                id_=integer(req.data,'id','Task');values=validate(req.data)
                if not db.execute('UPDATE tasks SET title=?,description=?,priority=?,status=?,due_date=?,updated=datetime("now","localtime") WHERE id=?',(*values,id_)).rowcount:raise ValidationError('Task not found.')
                message='Task updated.'
            elif req.path=='/tasks/toggle':toggle(db,integer(req.data,'id','Task'));message='Task status updated.'
            elif req.path=='/tasks/delete':
                if not db.execute('DELETE FROM tasks WHERE id=?',(integer(req.data,'id','Task'),)).rowcount:raise ValidationError('Task not found.')
                message='Task deleted.'
            else:req.respond('Not found.',404,'text/plain; charset=utf-8');return
        req.redirect('/',message)
    except ValidationError as error:req.redirect('/',error=str(error))
if __name__=='__main__':run(ROOT,route,initialize,8003,'tasks.db','Task Management App')
