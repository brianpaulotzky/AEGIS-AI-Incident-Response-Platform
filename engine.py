import sqlite3, hashlib, json
from datetime import datetime, timezone, timedelta
SLA={'P0':15,'P1':60,'P2':240,'P3':1440}
NEXT={'open':['triaged'],'triaged':['investigating'],'investigating':['contained'],'contained':['remediated'],'remediated':['closed'],'closed':[]}
def now(): return datetime.now(timezone.utc).isoformat()
class Engine:
 def __init__(self,path='cases.db'):
  self.db=sqlite3.connect(path); self.db.row_factory=sqlite3.Row; self.db.execute('pragma foreign_keys=on'); self.db.executescript('''CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY, source TEXT UNIQUE, account TEXT, score REAL, severity TEXT, status TEXT, owner TEXT, created TEXT, due TEXT, triaged TEXT); CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, case_id INTEGER REFERENCES cases(id), at TEXT, actor TEXT, action TEXT, detail TEXT); CREATE TABLE IF NOT EXISTS evidence(id INTEGER PRIMARY KEY, case_id INTEGER REFERENCES cases(id), content TEXT, digest TEXT); CREATE TABLE IF NOT EXISTS actions(id INTEGER PRIMARY KEY, case_id INTEGER REFERENCES cases(id), description TEXT, owner TEXT, done INTEGER DEFAULT 0);''')
 def log(self,i,actor,action,detail): self.db.execute('insert into audit(case_id,at,actor,action,detail) values(?,?,?,?,?)',(i,now(),actor,action,json.dumps(detail)))
 def ingest(self,source,account,score,critical=False,anomaly=False):
  if not 0<=score<=1: raise ValueError('invalid score')
  with self.db:
   old=self.db.execute('select id from cases where source=?',(source,)).fetchone()
   if old:return old[0]
   if not critical and not anomaly and score<.5:return None
   severity='P0' if critical else 'P1' if score>=.8 else 'P2' if score>=.5 else 'P3'
   owner=min(['analyst-a','analyst-b','analyst-c'],key=lambda a:self.db.execute("select count(*) from cases where owner=? and status!='closed'",(a,)).fetchone()[0]); t=now(); due=(datetime.fromisoformat(t)+timedelta(minutes=SLA[severity])).isoformat()
   i=self.db.execute('insert into cases(source,account,score,severity,status,owner,created,due) values(?,?,?,?,?,?,?,?)',(source,account,score,severity,'open',owner,t,due)).lastrowid; self.log(i,'system','intake',{'severity':severity,'owner':owner,'anomaly':anomaly,'critical':critical});return i
 def transition(self,i,status,actor):
  with self.db:
   c=self.db.execute('select * from cases where id=?',(i,)).fetchone()
   if not c or status not in NEXT[c['status']] or not actor or actor=='system':raise ValueError('invalid transition')
   if status=='closed' and (not self.db.execute('select 1 from evidence where case_id=?',(i,)).fetchone() or not self.db.execute('select 1 from actions where case_id=?',(i,)).fetchone() or self.db.execute('select 1 from actions where case_id=? and done=0',(i,)).fetchone()):raise ValueError('closure requires evidence and completed actions')
   self.db.execute('update cases set status=?,triaged=coalesce(triaged,?) where id=?',(status,now(),i));self.log(i,actor,'transition',status)
 def evidence(self,i,content,actor):
  with self.db:
   digest=hashlib.sha256(content.encode()).hexdigest();self.db.execute('insert into evidence(case_id,content,digest) values(?,?,?)',(i,content,digest));self.log(i,actor,'evidence',digest);return digest
 def action(self,i,description,owner,actor=None):
  with self.db:
   a=self.db.execute('insert into actions(case_id,description,owner) values(?,?,?)',(i,description,owner)).lastrowid;self.log(i,actor or owner,'corrective_action',a);return a
 def complete(self,a,actor):
  with self.db:
   c=self.db.execute('select case_id from actions where id=?',(a,)).fetchone();self.db.execute('update actions set done=1 where id=?',(a,));self.log(c[0],actor,'action_complete',a)
 def summary(self):
  return [dict(r) for r in self.db.execute("select severity,count(*) total,sum(status='closed') closed,sum(coalesce(triaged,?)>due) breached from cases group by severity",(now(),))]
