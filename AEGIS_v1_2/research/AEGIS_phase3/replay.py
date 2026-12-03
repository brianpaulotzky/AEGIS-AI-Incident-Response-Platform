import csv,gzip,json,sys
from engine import Engine
if __name__=='__main__':
 e=Engine(sys.argv[2] if len(sys.argv)>2 else 'cases.db'); n=0
 with gzip.open(sys.argv[1],'rt') as f:
  for r in csv.DictReader(f):
   n+=1;e.ingest('phase25:'+r['account']+':'+r['time'],r['account'],float(r['Full boosting']))
 print(json.dumps({'events':n,'cases':e.summary()},indent=2))
