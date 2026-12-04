from test_api import c
import api
from fastapi.testclient import TestClient

def user(c,role):
 assert c.post('/auth/users',json={'username':role,'password':'long-password-123','role':role}).status_code==200
 x=TestClient(api.app);x.headers['Authorization']='Bearer '+x.post('/auth/login',json={'username':role,'password':'long-password-123'}).json()['access_token'];return x

def test_unauthenticated(c):
 x=TestClient(api.app);assert x.get('/cases').status_code==401;assert x.get('/health').status_code==200
 x.headers['Authorization']='Bearer invalid';assert x.get('/cases').status_code==401

def test_roles(c):
 a=user(c,'auditor');assert a.get('/cases').status_code==200;assert a.post('/intake',json={}).status_code==403;assert a.get('/security/audit/verify').status_code==200
 b=user(c,'analyst');assert b.get('/security/audit').status_code==403;assert b.post('/intake',json={'source':'x','account':'x','score':.9}).status_code==200;assert b.post('/cases/1/transition',json={}).status_code==403

def test_actor_and_tamper(c):
 i=c.post('/intake',json={'source':'x','account':'x','score':.9}).json()['id'];u=user(c,'investigator');assert u.post(f'/cases/{i}/transition',json={'status':'triaged','actor':'forged'}).status_code==200
 assert c.get(f'/cases/{i}').json()['audit'][-1]['actor']=='investigator'
 assert c.get('/security/audit/verify').json()['valid']
 with api.security.connect(api.SECURITY_DB) as db:db.execute("UPDATE security_audit SET payload='tampered' WHERE id=1")
 assert not c.get('/security/audit/verify').json()['valid']
