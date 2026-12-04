import json, hashlib
from functools import lru_cache
from pathlib import Path
import numpy as np, pandas as pd, joblib
from pydantic import BaseModel, Field, ConfigDict, model_validator
from .benchmark import features
class Event(BaseModel):
 model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
 account:str=Field(min_length=1,max_length=100); group:str=Field(min_length=1,max_length=100)
 a:float; b:float; c:float; d:float; critical:bool=False
class Window(BaseModel):
 model_config=ConfigDict(extra='forbid')
 stream:str=Field(pattern=r'^[a-zA-Z0-9_-]{1,64}$'); time:int=Field(ge=0,lt=1000); events:list[Event]=Field(min_length=1,max_length=3000)
 @model_validator(mode='after')
 def unique(self):
  if len({e.account for e in self.events})!=len(self.events):raise ValueError('duplicate account')
  return self
@lru_cache(maxsize=1)
def models():return joblib.load(Path(__file__).parent/'live_models.joblib')
def transform(raw):
 d=pd.DataFrame(raw).sort_values(['account','time']).reset_index(drop=True)
 for c in 'abcd':
  g=d.groupby('account')[c];d[c+'_mean']=g.transform(lambda s:s.rolling(5,min_periods=1).mean());d[c+'_delta']=d[c]-g.transform(lambda s:s.shift().expanding().mean()).fillna(0)
 d['peer_count']=d.groupby(['time','group']).account.transform('nunique');return features(d)
def score(d):
 cols,m,iso,t=models();return m.predict_proba(d[cols])[:,1],-iso.score_samples(d[cols]),t
def process(e,w):
 db=e.db;db.execute('CREATE TABLE IF NOT EXISTS live_windows(stream TEXT,time INTEGER,digest TEXT,raw TEXT,result TEXT,PRIMARY KEY(stream,time))');db.commit()
 raw=[{**x.model_dump(),'time':w.time} for x in sorted(w.events,key=lambda x:x.account)];payload=json.dumps(raw,sort_keys=True);digest=hashlib.sha256(payload.encode()).hexdigest()
 old=db.execute('SELECT digest,result FROM live_windows WHERE stream=? AND time=?',(w.stream,w.time)).fetchone()
 if old:
  if old[0]!=digest:raise ValueError('conflicting window')
  return json.loads(old[1])
 last=db.execute('SELECT max(time) FROM live_windows WHERE stream=?',(w.stream,)).fetchone()[0]
 if w.time!=(0 if last is None else last+1):raise ValueError('windows must be contiguous and start at zero')
 history=[x for r in db.execute('SELECT raw FROM live_windows WHERE stream=? ORDER BY time',(w.stream,)) for x in json.loads(r[0])];d=transform(history+raw);d=d[d.time==w.time];p,a,t=score(d);results=[]
 from .explain import explain,summary
 explanations=explain(d)
 from engine import now,SLA
 from datetime import datetime,timedelta
 with db:
  for row,s,z,ex in zip(d.to_dict('records'),p,a,explanations):
   anomaly=bool(z>=t);critical=row['critical'];source='live:'+hashlib.sha256(json.dumps([w.stream,w.time,row['account']]).encode()).hexdigest();i=None
   severity='P0' if critical else 'P1' if s>=.8 else 'P2' if s>=.5 else 'P3' if anomaly else None
   if severity:
    owner=min(['analyst-a','analyst-b','analyst-c'],key=lambda x:db.execute("SELECT count(*) FROM cases WHERE owner=? AND status!='closed'",(x,)).fetchone()[0]);ts=now();due=(datetime.fromisoformat(ts)+timedelta(minutes=SLA[severity])).isoformat();i=db.execute('INSERT INTO cases(source,account,score,severity,status,owner,created,due) VALUES(?,?,?,?,?,?,?,?)',(source,row['account'],float(s),severity,'open',owner,ts,due)).lastrowid;e.log(i,'system','intake',{'severity':severity,'anomaly':anomaly,'critical':critical,'model':'phase2.5'})
   event=dict(account=row['account'],score=float(s),anomaly_score=float(z),anomaly=anomaly,severity=severity,case_id=i,critical=critical);event['explanation']=ex;event['investigation_summary']=summary(ex,event);results.append(event)
  result=dict(stream=w.stream,time=w.time,events=results);db.execute('INSERT INTO live_windows VALUES(?,?,?,?,?)',(w.stream,w.time,digest,payload,json.dumps(result)))
 return result
