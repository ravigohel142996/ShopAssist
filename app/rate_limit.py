"""Single-process request limiter for the local SQLite deployment.

Not a distributed rate limiter: use a shared atomic gateway/store in production.
Forwarded-IP headers are intentionally not trusted.
"""
from collections import deque
from threading import Lock
import time

class RateLimiter:
    def __init__(self, max_keys=10000):
        self.lock=Lock(); self.buckets={}; self.max_keys=max_keys
    def allow(self,key,limit,now=None):
        now=time.monotonic() if now is None else now
        with self.lock:
            if key not in self.buckets and len(self.buckets)>=self.max_keys:
                self.buckets={k:v for k,v in self.buckets.items() if v and now-v[-1]<60}
                if len(self.buckets)>=self.max_keys: return False
            bucket=self.buckets.setdefault(key,deque())
            while bucket and bucket[0]<=now-60: bucket.popleft()
            if len(bucket)>=limit: return False
            bucket.append(now); return True

def allow_postgres(db, peer, limit, now=None):
    """Atomic fixed-window count, shared by instances using the same database."""
    import hashlib
    now=int(time.time()) if now is None else int(now)
    key=hashlib.sha256(peer.encode('utf8')).hexdigest()
    window=now//60
    row=db.execute('''INSERT INTO request_limits(client_hash,window_start,hits) VALUES(?,?,1)
        ON CONFLICT(client_hash) DO UPDATE SET
          hits=CASE WHEN request_limits.window_start=excluded.window_start THEN request_limits.hits+1 ELSE 1 END,
          window_start=excluded.window_start
        RETURNING hits''',(key,window)).fetchone()
    return row['hits']<=limit
