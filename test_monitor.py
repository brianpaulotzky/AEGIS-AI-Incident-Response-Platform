from test_api import c
from test_live import window
from inference.monitor import drift,reference,metrics
import numpy as np

def test_drift():
 a=np.arange(1000);assert drift(a,a)['psi']==0;assert drift(a,a+2000)['status']=='high'
def test_reference():
 r=reference();assert len(r)==14400;assert len(r.columns)==50;assert metrics(r.y,r.risk_score)['ap']>0

def test_monitor_api(c):
 assert c.get('/monitoring/report/demo').json()['n']==0
 w=window();assert c.post('/telemetry/window',json=w).status_code==200
 x=dict(stream='demo',time=0,account='a',label=1)
 assert c.post('/monitoring/labels',json=x).status_code==200
 assert c.post('/monitoring/labels',json=x).status_code==200
 assert c.post('/monitoring/labels',json={**x,'label':0}).status_code==409
 assert c.post('/monitoring/labels',json={**x,'account':'missing'}).status_code==409
 r=c.get('/monitoring/report/demo').json();assert r['n']==2 and r['labeled_n']==1 and r['performance'] is None
 assert len(c.get('/monitoring/registry').json()['champion']['sha256'])==64

def test_full_report(c):
 w=window();w['events']=[dict(account=str(i),group='g',a=1,b=2,c=3,d=4) for i in range(200)]
 assert c.post('/telemetry/window',json=w).status_code==200
 r=c.get('/monitoring/report/demo');assert r.status_code==200,r.text
 assert len(r.json()['features'])==49
