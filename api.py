import os, sqlite3, shutil, threading
from pathlib import Path
from contextlib import contextmanager
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
import security
from contextlib import closing
from contextvars import ContextVar
ACTOR=ContextVar("actor",default=None)
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel, Field
from engine import Engine, NEXT
ROOT=Path(__file__).parent; DATA=ROOT/'data'; DB=Path(os.getenv('AEGIS_DB',str(ROOT/'runtime.db'))); LOCK=threading.RLock()
SECURITY_DB=Path(os.getenv("AEGIS_SECURITY_DB",str(ROOT/"security.db")))
app=FastAPI(title='AEGIS local synthetic incident command')
@app.middleware('http')
async def local_browser_guard(request: Request, call_next):
 if request.method not in ('GET','HEAD','OPTIONS') and request.headers.get('origin') not in (None,'http://localhost:8000','http://127.0.0.1:8000',*filter(None,os.getenv('AEGIS_ALLOWED_ORIGINS','').split(','))):
  return JSONResponse({'detail':'cross-origin mutation rejected'},status_code=403)
 return await call_next(request)
@app.middleware('http')
async def access_control(request:Request,call_next):
 path=request.url.path;method=request.method
 if path=='/metrics':
  import hmac
  expected=os.getenv('AEGIS_METRICS_TOKEN','')
  if len(expected)>=32 and hmac.compare_digest(request.headers.get('authorization','').encode(),('Bearer '+expected).encode()):return await call_next(request)
 if path in ('/','/health','/docs','/openapi.json','/redoc','/auth/login'):return await call_next(request)
 try:
  with closing(security.connect(SECURITY_DB)) as db:
   user=security.identity(db,request.headers.get('authorization',''));role=user['role']
   allowed={'admin','investigator','analyst','auditor'} if method=='GET' else {'admin'}
   if method=='POST' and path in ('/intake','/telemetry/window','/monitoring/labels','/graph/analyze'):allowed={'admin','analyst'}
   if method=='POST' and (path.startswith('/cases/') or path.startswith('/actions/')):allowed={'admin','investigator'}
   if path.startswith('/auth/users'):allowed={'admin'}
   if path.startswith('/security/audit'):allowed={'admin','auditor'}
   if role not in allowed:raise HTTPException(403,'Role not authorized')
   token=ACTOR.set(user['name'])
   try:
    if method not in ('GET','HEAD','OPTIONS'):security.append(db,user['name'],'request',{'method':method,'path':path})
    response=await call_next(request)
    if method not in ('GET','HEAD','OPTIONS'):security.append(db,user['name'],'response',{'method':method,'path':path,'status':response.status_code})
    return response
   finally:ACTOR.reset(token)
 except HTTPException as ex:return JSONResponse({'detail':ex.detail},status_code=ex.status_code)
class Login(BaseModel):
 username:str=Field(max_length=64);password:str=Field(max_length=256)
class NewUser(Login):
 role:str
@app.post('/auth/login')
def auth_login(x:Login):
 with closing(security.connect(SECURITY_DB)) as db:
  try:token=security.login(db,x.username,x.password)
  except HTTPException:
   security.append(db,x.username,'login_failed',{});raise
  security.append(db,x.username,'login_success',{});return {'access_token':token,'token_type':'bearer','expires_in':1800}
@app.post('/auth/users')
def add_user(x:NewUser):
 with closing(security.connect(SECURITY_DB)) as db:
  with db:security.create(db,x.username,x.password,x.role)
 return {'username':x.username,'role':x.role}
@app.get('/auth/users')
def users():
 with closing(security.connect(SECURITY_DB)) as db:return [dict(r) for r in db.execute('SELECT name,role,active FROM users')]
@app.get('/security/audit/verify')
def audit_verify():
 with closing(security.connect(SECURITY_DB)) as db:return security.verify(db)
@app.get('/security/audit')
def audit_list():
 with closing(security.connect(SECURITY_DB)) as db:return [dict(r) for r in db.execute('SELECT * FROM security_audit ORDER BY id DESC LIMIT 200')]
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
  try:e.transition(i,x.status,ACTOR.get())
  except ValueError as ex:raise HTTPException(409,str(ex))
  return case(e,i)
@app.post('/cases/{i}/evidence')
def evidence(i:int,x:Evidence):
 with engine() as e:
  if case(e,i)['status']=='closed':raise HTTPException(409,'closed case')
  return {'digest':e.evidence(i,x.content,ACTOR.get())}
@app.post('/cases/{i}/actions')
def action(i:int,x:Action):
 with engine() as e:
  if case(e,i)['status']=='closed':raise HTTPException(409,'closed case')
  return {'id':e.action(i,x.description,x.owner,actor=ACTOR.get())}
@app.post('/actions/{i}/complete')
def complete(i:int,x:Actor):
 with engine() as e:
  r=e.db.execute('select case_id from actions where id=?',(i,)).fetchone()
  if not r:raise HTTPException(404,'action not found')
  if case(e,r[0])['status']=='closed':raise HTTPException(409,'closed case')
  e.complete(i,ACTOR.get());return {'done':True}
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

@app.get('/cases/{i}/explanation')
def case_explanation(i:int):
 with engine() as e:
  case(e,i)
  exists=e.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='live_windows'").fetchone()
  if exists:
   import json
   for r in e.db.execute('SELECT result FROM live_windows'):
    for event in json.loads(r[0])['events']:
     if event['case_id']==i and 'explanation' in event:return {'explanation':event['explanation'],'investigation_summary':event['investigation_summary']}
  raise HTTPException(404,'No stored v1.3 explanation for this case')

@app.get('/explainability/global')
def global_explanation():
 return pd.read_csv(DATA/'feature_importance.csv').to_dict('records')

from inference import monitor
class GroundTruth(BaseModel):
 stream:str=Field(pattern=r'^[a-zA-Z0-9_-]{1,64}$');time:int=Field(ge=0,lt=1000);account:str=Field(min_length=1,max_length=100);label:int=Field(ge=0,le=1,strict=True)
@app.post('/monitoring/labels')
def monitoring_label(x:GroundTruth):
 with engine() as e:
  try:monitor.label(e.db,x.stream,x.time,x.account,x.label)
  except ValueError as ex:raise HTTPException(409,str(ex))
 return {'stored':True}
@app.get('/monitoring/report/{stream}')
def monitoring_report(stream:str):
 with engine() as e:return monitor.report(e.db,stream)
@app.get('/monitoring/registry')
def monitoring_registry():
 return {'champion':{'version':'phase2.5-v1.2','sha256':monitor.version()},'challengers':[],'promotion':'manual only'}

import investigator
from typing import Literal
class DraftRequest(BaseModel):
 question:str=Field(min_length=1,max_length=1000)
 provider:Literal['local','openai']='local'
class DraftReview(BaseModel):
 decision:Literal['approved','rejected']
 note:str=Field(min_length=1,max_length=1000)
@app.post('/cases/{i}/drafts')
def create_draft(i:int,x:DraftRequest):
 with engine() as e:
  case(e,i);docs,timeline=investigator.retrieve(e.db,i,x.question)
 try:output=investigator.generate(docs,x.question,x.provider)
 except ValueError as ex:raise HTTPException(422,str(ex))
 with engine() as e:
  d=investigator.save(e.db,i,ACTOR.get(),x.provider,docs,timeline,output)
  return {'id':d,'status':'pending','output':output}
@app.get('/cases/{i}/drafts')
def list_drafts(i:int):
 with engine() as e:
  case(e,i);return investigator.read(e.db,i)
@app.post('/cases/{i}/drafts/{d}/review')
def review_draft(i:int,d:int,x:DraftReview):
 with engine() as e:
  case(e,i)
  try:investigator.review(e.db,i,d,ACTOR.get(),x.decision,x.note)
  except ValueError as ex:raise HTTPException(409,str(ex))
 return {'status':x.decision,'executed':False}

import graph_intel
class GraphAccount(BaseModel):
 account:str=Field(min_length=1,max_length=100)
 risk:float=Field(ge=0,le=1)
 device:str|None=Field(default=None,max_length=100)
 ip:str|None=Field(default=None,max_length=100)
class GraphSnapshot(BaseModel):
 accounts:list[GraphAccount]=Field(min_length=1,max_length=1000)
@app.post('/graph/analyze')
def graph_analyze(x:GraphSnapshot):
 try:return graph_intel.analyze([r.model_dump() for r in x.accounts])
 except ValueError as ex:raise HTTPException(422,str(ex))
@app.get('/graph/benchmark')
def graph_results():
 import json
 return json.loads((DATA/'graph_benchmark.json').read_text())

@app.get('/optimization/report')
def optimization_report():
 import json
 return json.loads((DATA/'optimization.json').read_text())

# v2.0: metrics are authenticated, with a dedicated auditor credential for scraping.
from observability import MetricsMiddleware, registry, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response
app.add_middleware(MetricsMiddleware)
@app.get('/metrics',include_in_schema=False)
def metrics():return Response(generate_latest(registry),headers={'Content-Type':CONTENT_TYPE_LATEST})
