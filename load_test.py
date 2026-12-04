"""Local ASGI benchmark, not network or production capacity."""
import asyncio, tempfile, os, time, json
from pathlib import Path
import httpx, numpy as np
import api
async def main():
 with tempfile.TemporaryDirectory() as tmp:
  api.DB=Path(tmp)/'runtime.db';api.SECURITY_DB=Path(tmp)/'security.db';os.environ['AEGIS_SECRET']='benchmark-only-'*4
  with api.security.connect(api.SECURITY_DB) as db:api.security.create(db,'bench','benchmark-password','auditor')
  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=api.app),base_url='http://test') as c:
   token=(await c.post('/auth/login',json={'username':'bench','password':'benchmark-password'})).json()['access_token'];c.headers['Authorization']='Bearer '+token
   await c.get('/summary');results=[]
   for concurrency in [1,4,8]:
    sem=asyncio.Semaphore(concurrency);start=time.perf_counter()
    async def request():
     async with sem:
      t=time.perf_counter();r=await c.get('/summary');return (time.perf_counter()-t,r.status_code)
    rows=await asyncio.gather(*(request() for _ in range(120)));elapsed=time.perf_counter()-start
    results.append(dict(concurrency=concurrency,requests=len(rows),success=sum(s==200 for _,s in rows),rps=len(rows)/elapsed,p50_ms=float(np.percentile([t*1000 for t,_ in rows],50)),p95_ms=float(np.percentile([t*1000 for t,_ in rows],95))))
   print(json.dumps(results,indent=2))
if __name__=='__main__':asyncio.run(main())
