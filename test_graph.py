from test_api import c
from test_security import user
from graph_intel import analyze
import pytest

def test_shared():
 r=analyze([dict(account='a',risk=.9,device='d'),dict(account='b',risk=.2,device='d'),dict(account='c',risk=.1)])
 assert len(r['edges'])==1 and r['nodes'][0]['peer_risk']==.2 and r['nodes'][2]['degree']==0
 assert r['nodes'][0]['community']==r['nodes'][1]['community']
def test_hub():
 r=analyze([dict(account=str(i),risk=.1,ip='shared') for i in range(31)])
 assert not r['edges'] and r['suppressed_entities']==1
def test_duplicate():
 with pytest.raises(ValueError):analyze([dict(account='a',risk=.2)]*2)
def test_api_graph(c):
 payload={'accounts':[{'account':'a','risk':.2}]}
 assert c.post('/graph/analyze',json=payload).status_code==200
 assert user(c,'auditor').post('/graph/analyze',json=payload).status_code==403
 assert c.get('/graph/benchmark').status_code==200
