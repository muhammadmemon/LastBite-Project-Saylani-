"""Priority queue. Building with pushes is O(n log n); each pop is O(log n)."""
import heapq
from datetime import datetime
from services.fairmatch import eligible

def rank(donations, now=None):
    now = now or datetime.now()
    heap = []
    for d in donations:
        if eligible(d, now):
            # earliest deadline, then expiry, then the larger quantity at risk
            heapq.heappush(heap, (d["collection_deadline"], d["expiry_date"], -d["remaining_quantity"], d["id"], d))
    ordered = []
    while heap:
        d = dict(heapq.heappop(heap)[-1])
        d["hours_left"] = round((datetime.fromisoformat(d["collection_deadline"]) - now).total_seconds() / 3600, 1)
        ordered.append(d)
    return ordered
