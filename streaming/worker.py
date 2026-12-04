"""Kafka -> authenticated existing API -> PostgreSQL receipt -> Kafka offset commit.
SQLite remains the case system of record; PostgreSQL stores streaming receipts.
"""
import os,json,requests
from .core import handle, PermanentError, RetryableError
class PostgresStore:
    def __init__(self,dsn):
        import psycopg
        self.db=psycopg.connect(dsn,autocommit=True)
        self.db.execute('CREATE TABLE IF NOT EXISTS stream_receipts (id text PRIMARY KEY, receipt jsonb NOT NULL, created_at timestamptz DEFAULT now())')
    def get(self,key):
        row=self.db.execute('SELECT receipt FROM stream_receipts WHERE id=%s',(key,)).fetchone()
        return row[0] if row else None
    def save(self,key,value):
        from psycopg.types.json import Jsonb
        self.db.execute('INSERT INTO stream_receipts(id,receipt) VALUES(%s,%s) ON CONFLICT DO NOTHING',(key,Jsonb(value)))
        return self.get(key)
class API:
    def __init__(self,url,user,password): self.url=url;self.user=user;self.password=password;self.token=None
    def __call__(self,payload):
        try:
            if not self.token:
                r=requests.post(self.url+'/auth/login',json={'username':self.user,'password':self.password},timeout=15)
                if r.status_code!=200: raise RuntimeError('Worker authentication failed; check configuration')
                self.token=r.json()['access_token']
            r=requests.post(self.url+'/telemetry/window',json=payload,headers={'Authorization':'Bearer '+self.token},timeout=120)
        except requests.RequestException as e: raise RetryableError('API transport error') from e
        if r.status_code==401: self.token=None;raise RetryableError('Token expired')
        if r.status_code in (400,409,422): raise PermanentError('API rejected window: '+str(r.status_code))
        if r.status_code>=500 or r.status_code==429: raise RetryableError('API unavailable: '+str(r.status_code))
        if r.status_code!=200: raise RuntimeError('Unexpected API response: '+str(r.status_code))
        return r.json()
def main():
    from confluent_kafka import Consumer,Producer
    broker=os.getenv('KAFKA_BOOTSTRAP','kafka:9092');topic='aegis.telemetry';dlq='aegis.dead'
    store=PostgresStore(os.environ['POSTGRES_DSN']);api=API(os.getenv('AEGIS_API','http://api:8000'),os.environ['AEGIS_WORKER_USER'],os.environ['AEGIS_WORKER_PASSWORD'])
    c=Consumer({'bootstrap.servers':broker,'group.id':'aegis-inference','enable.auto.commit':False,'auto.offset.reset':'earliest','max.poll.interval.ms':900000});p=Producer({'bootstrap.servers':broker,'enable.idempotence':True});c.subscribe([topic])
    try:
        while True:
            m=c.poll(1)
            if m is None:continue
            if m.error():raise RuntimeError(str(m.error()))
            try: payload=json.loads(m.value()); receipt=handle(payload,store,api)
            except (ValueError,UnicodeError):receipt={'status':'dead','reason':'invalid JSON','raw_hex':m.value().hex()}
            if receipt['status']=='dead':
                errors=[]
                p.produce(dlq,key=f'{m.topic()}:{m.partition()}:{m.offset()}',value=json.dumps(receipt),on_delivery=lambda err,msg:errors.append(err) if err else None)
                if p.flush(30) or errors:raise RuntimeError('DLQ delivery failed')
            c.commit(message=m,asynchronous=False)
    finally:c.close()
if __name__=='__main__':main()
