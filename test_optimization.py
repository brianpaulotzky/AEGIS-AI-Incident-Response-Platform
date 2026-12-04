from test_api import c
from pathlib import Path
import json

def test_optimization_report(c):
 r=c.get('/optimization/report');assert r.status_code==200
 d=r.json();assert not d['live_promoted'];assert len(d['results'])==16
 assert d['champion']==max([x for x in d['results'] if x['split']=='test' and x['model']!='calibrated_champion'],key=lambda x:x['selection_ap'])['model']

def test_optimization_unauthorized(c):
 from fastapi.testclient import TestClient
 from api import app
 assert TestClient(app).get('/optimization/report').status_code==401
