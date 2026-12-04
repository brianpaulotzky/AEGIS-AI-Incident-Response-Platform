import pytest
from fastapi.testclient import TestClient
import api
@pytest.fixture
def c(tmp_path,monkeypatch):
 monkeypatch.setattr(api,'DB',tmp_path/'test.db');monkeypatch.setattr(api,'SECURITY_DB',tmp_path/'security.db');monkeypatch.setenv('AEGIS_SECRET','test-only-secret-'*4)
 with api.security.connect(api.SECURITY_DB) as db:api.security.create(db,'testadmin','test-password-123','admin')
 client=TestClient(api.app);token=client.post('/auth/login',json={'username':'testadmin','password':'test-password-123'}).json()['access_token'];client.headers['Authorization']='Bearer '+token;return client
def test_summary(c):
 assert sum(x['total'] for x in c.get('/summary').json()['severity'])==2783
@pytest.mark.parametrize('name',sorted(api.TABLES))
def test_research(c,name):assert len(c.get('/research/'+name).json())>0
def test_drift(c):assert c.get('/drift').json()['reference_n']==14400
def test_lifecycle(c):
 x={'source':'test','account':'demo','score':0,'critical':True};i=c.post('/intake',json=x).json()['id'];assert c.post('/intake',json=x).json()['id']==i
 assert c.get(f'/cases/{i}').json()['case']['severity']=='P0'
 for s in ['triaged','investigating','contained','remediated']:assert c.post(f'/cases/{i}/transition',json={'status':s,'actor':'a'}).status_code==200
 assert c.post(f'/cases/{i}/transition',json={'status':'closed','actor':'a'}).status_code==409
 assert c.post(f'/cases/{i}/evidence',json={'content':'demo','actor':'a'}).status_code==200
 a=c.post(f'/cases/{i}/actions',json={'description':'demo','owner':'a'}).json()['id'];assert c.post(f'/actions/{a}/complete',json={'actor':'a'}).status_code==200
 assert c.post(f'/cases/{i}/transition',json={'status':'closed','actor':'a'}).status_code==200
def test_validation(c):
 assert c.get('/cases/999999').status_code==404
 assert c.post('/intake',json={'source':'x','account':'x','score':2}).status_code==422
 assert c.post('/intake',json={'source':'x','account':'x','score':.1}).json()['id'] is None
