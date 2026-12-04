import sqlite3
from fastapi.testclient import TestClient
import api
from backup import backup

def test_metrics(monkeypatch):
 monkeypatch.setenv('AEGIS_METRICS_TOKEN','m'*40);monkeypatch.setenv('AEGIS_SECRET','s'*40)
 with TestClient(api.app) as c:
  assert c.get('/metrics').status_code==401
  c.get('/health');c.get('/random-private-identifier')
  r=c.get('/metrics',headers={'Authorization':'Bearer '+'m'*40})
  assert r.status_code==200 and 'aegis_http_requests_total' in r.text and 'random-private-identifier' not in r.text

def test_backup(tmp_path):
 for name in ['a','b']:
  with sqlite3.connect(tmp_path/name) as db:db.execute('create table sample(x)');db.execute('insert into sample values (1)')
 m=backup(tmp_path/'a',tmp_path/'b',tmp_path/'out');assert len(m)==2
 with sqlite3.connect(tmp_path/'out/runtime.db') as db:assert db.execute('select x from sample').fetchone()==(1,)
