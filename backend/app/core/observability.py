from collections import defaultdict, deque
from time import monotonic
from fastapi import HTTPException, Request
from app.core.config import get_settings
class RequestMetrics:
    def __init__(self): self.total=0; self.errors=0; self.latencies=deque(maxlen=500)
    def record(self,status:int,elapsed:float): self.total+=1; self.errors+=status>=400; self.latencies.append(elapsed)
    def snapshot(self): return {'recent_queries':self.total,'error_count':self.errors,'average_latency_ms':round((sum(self.latencies)/len(self.latencies)*1000) if self.latencies else 0,2)}
metrics=RequestMetrics(); _hits: dict[str,deque[float]]=defaultdict(deque)
def enforce_rate_limit(request: Request) -> None:
    s=get_settings(); key=request.client.host if request.client else 'unknown'; now=monotonic(); q=_hits[key]
    while q and q[0] <= now-s.rate_limit_window_seconds: q.popleft()
    if len(q)>=s.rate_limit_requests: raise HTTPException(status_code=429,detail='Rate limit exceeded.')
    q.append(now)
