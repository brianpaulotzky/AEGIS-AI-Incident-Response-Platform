import os, sqlite3, shutil, threading
from pathlib import Path
from contextlib import contextmanager
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel, Field
from engine import Engine, NEXT
ROOT=Path(__file__).parent; DATA=ROOT/'data'; DB=Path(os.getenv('AEGIS_DB',str(ROOT/'runtime.db'))); LOCK=threading.RLock()
app=FastAPI(title='AEGIS local synthetic incident command')
@app.middleware('http')
async def local_browser_guard(request: Request, call_next):
 if request.method not in ('GET','HEAD','OPTIONS') and request.headers.get('origin') not in (None,'http://localhost:8000','http://127.0.0.1:8000'):
  return JSONResponse({'detail':'cross-origin mutation rejected'},status_code=403)
 return await call_next(request)
@app.get('/',response_class=HTMLResponse)
def home(): return (ROOT/'web.html').read_text()
@contextmanager
def engine():
 with LOCK:
  if not DB.exists():
   DB.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(DATA/'seed.db',DB)
  e=Engine(str(DB))
  try: yield e
  finally: e.db.close()
class Intake(BaseModel):
 source:str=Field(min_length=1,max_length=200); account:str=Field(min_length=1,max_length=200); score:float=Field(ge=0,le=1); critical:bool=False; anomaly:bool=False
class Transition(BaseModel):
 status:str; actor:str=Field(min_length=1,max_length=100)
class Evidence(BaseModel):
 content:str=Field(min_length=1,max_length=10000); actor:str=Field(min_length=1,max_length=100)
class Action(BaseModel):
 description:str=Field(min_length=1,max_length=1000); owner:str=Field(min_length=1,max_length=100)
class Actor(BaseModel):
 actor:str=Field(min_length=1,max_length=100)
def case(e,i):
 r=e.db.execute('select * from cases where id=?',(i,)).fetchone()
 if r is None: raise HTTPException(404,'case not found')
 return dict(r)
@app.get('/health')
def health(): return {'status':'ok','mode':'local synthetic demo'}
@app.get('/summary')
def summary():
 with engine() as e: return {'severity':e.summary(),'owners':[dict(r) for r in e.db.execute("select owner,count(*) total from cases where status!='closed' group by owner")]}
@app.get('/cases')
def cases(limit:int=100,offset:int=0,severity:str|None=None):
 if not 1<=limit<=500 or offset<0: raise HTTPException(422,'invalid pagination')
 with engine() as e: return [dict(r) for r in e.db.execute('select * from cases where (? is null or severity=?) order by severity,id limit ? offset ?',(severity,severity,limit,offset))]
@app.get('/cases/{i}')
def detail(i:int):
 with engine() as e:
  c=case(e,i); return {'case':c,'next':NEXT[c['status']],**{t:[dict(r) for r in e.db.execute(f'select * from {t} where case_id=? order by id',(i,))] for t in ('audit','evidence','actions')}}
@app.post('/intake')
def intake(x:Intake):
 if x.source.startswith("live:"):raise HTTPException(422,"reserved source prefix")
 with engine() as e:
  old=e.db.execute('select account,score,severity from cases where source=?',(x.source,)).fetchone()
  expected='P0' if x.critical else 'P1' if x.score>=.8 else 'P2' if x.score>=.5 else 'P3' if x.anomaly else None
  if old and (old['account']!=x.account or old['score']!=x.score or old['severity']!=expected): raise HTTPException(409,'conflicting source ID')
  return {'id':e.ingest(**x.model_dump())}
@app.post('/cases/{i}/transition')
def transition(i:int,x:Transition):
 with engine() as e:
  case(e,i)
  try:e.transition(i,x.status,x.actor)
  except ValueError as ex:raise HTTPException(409,str(ex))
  return case(e,i)
@app.post('/cases/{i}/evidence')
def evidence(i:int,x:Evidence):
 with engine() as e:
  if case(e,i)['status']=='closed':raise HTTPException(409,'closed case')
  return {'digest':e.evidence(i,x.content,x.actor)}
@app.post('/cases/{i}/actions')
def action(i:int,x:Action):
 with engine() as e:
  if case(e,i)['status']=='closed':raise HTTPException(409,'closed case')
  return {'id':e.action(i,x.description,x.owner)}
@app.post('/actions/{i}/complete')
def complete(i:int,x:Actor):
 with engine() as e:
  r=e.db.execute('select case_id from actions where id=?',(i,)).fetchone()
  if not r:raise HTTPException(404,'action not found')
  if case(e,r[0])['status']=='closed':raise HTTPException(409,'closed case')
  e.complete(i,x.actor);return {'done':True}
TABLES={'ml','metrics','predictions','staffing','effects','sla','thresholds'}
@app.get('/research/{name}')
def research(name:str):
 if name not in TABLES:raise HTTPException(404,'unknown table')
 return pd.read_csv(DATA/f'{name}.csv').astype(object).where(lambda d:d.notna(),None).to_dict('records')
@app.get('/drift')
def drift():
 import numpy as np
 s=pd.read_csv(DATA/'test_scores.csv.gz')['Full boosting'].to_numpy(); a,b=np.array_split(s,2); bins=np.linspace(0,1,11); p=(np.histogram(a,bins)[0]+.5)/(len(a)+5); q=(np.histogram(b,bins)[0]+.5)/(len(b)+5)
 return {'psi':float(((q-p)*np.log(q/p)).sum()),'reference_n':len(a),'comparison_n':len(b),'note':'Retrospective score drift only; row-order halves of synthetic replay, not live monitoring'}

from inference.live import Window, process
@app.post('/telemetry/window')
def telemetry(w:Window):
 with engine() as e:
  try:return process(e,w)
  except ValueError as ex:raise HTTPException(409,str(ex))
