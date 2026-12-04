from streaming.core import handle,identity,PermanentError,RetryableError
class Store:
 def __init__(self):self.d={}
 def get(self,k):return self.d.get(k)
 def save(self,k,v):return self.d.setdefault(k,v)
def test_duplicate():
 s=Store();calls=[]
 def f(p):calls.append(p);return {'ok':True}
 assert handle({'a':1},s,f)==handle({'a':1},s,f);assert len(calls)==1
def test_retry():
 s=Store();calls=[]
 def f(p):
  calls.append(p)
  if len(calls)<3:raise RetryableError('temporary')
  return 1
 assert handle({},s,f,sleep=lambda _:None)['attempts']==3
def test_dead():
 def f(p):raise PermanentError('bad')
 assert handle({},Store(),f)['attempts']==1
def test_exhaustion():
 def f(p):raise RetryableError('bad')
 assert handle({},Store(),f,sleep=lambda _:None)['status']=='dead'
def test_canonical():assert identity({'a':1,'b':2})==identity({'b':2,'a':1})
def test_storage_failure():
 class Broken(Store):
  def save(self,k,v):raise OSError('db down')
 import pytest
 with pytest.raises(OSError):handle({},Broken(),lambda p:1)
