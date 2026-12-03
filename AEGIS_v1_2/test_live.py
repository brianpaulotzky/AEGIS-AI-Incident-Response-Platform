from test_api import c
from inference.live import transform,score,models
import numpy as np

def window(t=0):return {'stream':'demo','time':t,'events':[dict(account='a',group='g',a=1,b=2,c=3,d=4,critical=True),dict(account='b',group='g',a=0,b=0,c=0,d=0)]}
def test_live(c):
 w=window();r=c.post('/telemetry/window',json=w);assert r.status_code==200,r.text
 x=r.json();assert x['events'][0]['severity']=='P0';i=x['events'][0]['case_id'];assert c.get(f'/cases/{i}').json()['case']['severity']=='P0';assert c.post('/telemetry/window',json=w).json()==x
 assert c.post('/telemetry/window',json=window(1)).status_code==200
 w['events'][0]['a']=2;assert c.post('/telemetry/window',json=w).status_code==409
 assert c.post('/telemetry/window',json=window(3)).status_code==409
 def raw(t):return [{**x,'time':t} for x in window(t)['events']]
 p,_,_=score(transform(raw(0)+raw(1)));assert np.isfinite(p).all()
def test_no_labels(c):
 w=window();w['events'][0]['y']=1;assert c.post('/telemetry/window',json=w).status_code==422
def test_duplicate(c):
 w=window();w['events'].append(w['events'][0]);assert c.post('/telemetry/window',json=w).status_code==422
def test_prefix_invariance():
 a=[{**x,'time':t} for t in range(3) for x in window(t)['events']];x=transform(a[:4]);y=transform(a);cols=models()[0];np.testing.assert_allclose(x[cols],y[y.time<2][cols])
def test_reserved(c):assert c.post('/intake',json=dict(source='live:fake',account='x',score=.9)).status_code==422
