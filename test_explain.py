from test_api import c
from test_live import window
from inference.live import transform,models
from inference.explain import explain
import numpy as np

def test_additivity():
 d=transform([{**x,'time':0} for x in window()['events']]);r=explain(d)
 for x in r:
  assert len(x['factors'])==47
  assert abs(x['baseline']+sum(f['contribution'] for f in x['factors'])-x['raw_score'])<1e-6
  assert abs(1/(1+np.exp(-x['raw_score']))-x['probability'])<1e-9

def test_persisted_explanation(c):
 r=c.post('/telemetry/window',json=window()).json()['events'][0];assert r['investigation_summary']['critical_override'];q=c.get('/cases/%s/explanation'%r['case_id']);assert q.status_code==200;assert q.json()['explanation']==r['explanation']

def test_global(c):
 r=c.get('/explainability/global');assert r.status_code==200;assert len(r.json())==47

def test_legacy(c):
 assert c.get('/cases/1/explanation').status_code==404
