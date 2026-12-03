import unittest
from engine import Engine
class Tests(unittest.TestCase):
 def setUp(self):self.e=Engine(':memory:')
 def test_override(self):
  i=self.e.ingest('a','a',.01,critical=True);self.assertEqual(self.e.summary()[0]['severity'],'P0');self.assertEqual(i,self.e.ingest('a','a',.9))
 def test_anomaly(self):self.assertIsNotNone(self.e.ingest('a','a',.01,anomaly=True))
 def test_low(self):self.assertIsNone(self.e.ingest('a','a',.01))
 def test_lifecycle(self):
  i=self.e.ingest('a','a',.9)
  with self.assertRaises(ValueError):self.e.transition(i,'closed','a')
  for s in ['triaged','investigating','contained','remediated']:self.e.transition(i,s,'a')
  with self.assertRaises(ValueError):self.e.transition(i,'closed','a')
  self.e.evidence(i,'synthetic evidence','a');a=self.e.action(i,'review control','a');self.e.complete(a,'a');self.e.transition(i,'closed','a');self.assertEqual(self.e.summary()[0]['closed'],1)
 def test_assignment(self):
  for i in range(3):self.e.ingest(str(i),'a',.9)
  self.assertEqual(self.e.db.execute('select count(distinct owner) from cases').fetchone()[0],3)
if __name__=='__main__':unittest.main()
