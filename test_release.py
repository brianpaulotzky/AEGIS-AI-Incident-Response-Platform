from test_api import c
def test_home(c):
 assert 'AEGIS / Incident Command' in c.get('/').text
def test_origin(c):
 assert c.post('/intake',headers={'origin':'https://example.org'},json={}).status_code==403
def test_conflict(c):
 x=dict(source='unique',account='a',score=.9)
 assert c.post('/intake',json=x).status_code==200
 assert c.post('/intake',json={**x,'account':'b'}).status_code==409
def test_pagination(c):
 assert c.get('/cases?limit=501').status_code==422
 assert c.get('/research/unknown').status_code==404
