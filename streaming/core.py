"""Transport-independent durable processing; one ordered worker per consumer group."""
import hashlib,json,time

def canonical(payload): return json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False)
def identity(payload): return hashlib.sha256(canonical(payload).encode()).hexdigest()

def handle(payload,store,submit,attempts=3,sleep=time.sleep):
    key=identity(payload)
    previous=store.get(key)
    if previous is not None: return previous
    for attempt in range(1,attempts+1):
        try:
            result=submit(payload)
        except PermanentError as exc:
            return store.save(key,{'status':'dead','reason':str(exc),'payload':payload,'attempts':attempt})
        except RetryableError as exc:
            if attempt==attempts:
                return store.save(key,{'status':'dead','reason':str(exc),'payload':payload,'attempts':attempt})
            sleep(min(2**(attempt-1),8))
        else:
            return store.save(key,{'status':'processed','result':result,'attempts':attempt})
class PermanentError(Exception): pass
class RetryableError(Exception): pass
