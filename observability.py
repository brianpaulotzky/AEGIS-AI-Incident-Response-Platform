"""Bounded-cardinality, process-local metrics; no account identifiers."""
from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from time import perf_counter
registry=CollectorRegistry()
requests=Counter('aegis_http_requests','HTTP requests',['method','route','status'],registry=registry)
latency=Histogram('aegis_http_duration_seconds','HTTP response latency',['method','route'],registry=registry)
class MetricsMiddleware:
 def __init__(self,app): self.app=app
 async def __call__(self,scope,receive,send):
  if scope['type']!='http' or scope['path']=='/metrics':return await self.app(scope,receive,send)
  start=perf_counter();status=500
  async def capture(message):
   nonlocal status
   if message['type']=='http.response.start':status=message['status']
   await send(message)
  try:await self.app(scope,receive,capture)
  finally:
   route=getattr(scope.get('route'),'path','unmatched');method=scope['method'] if scope['method'] in ('GET','POST','PUT','PATCH','DELETE','HEAD','OPTIONS') else 'OTHER'
   requests.labels(method,route,str(status)).inc();latency.labels(method,route).observe(perf_counter()-start)
