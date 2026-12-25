# Five-minute demo
Reset the database first. Use one browser window and log out between roles.
1. (30s) Landing page: the problem and the donate, match, deliver loop.
2. (45s) donor@example.com: show stats, add a donation.
3. (90s) admin@example.com: approve it, show Rescue Radar, click Run FairMatch, explain the quantity split.
4. (60s) Assign Ali Demo to the first Fresh bread delivery; point out distance and workload.
5. (60s) volunteer@example.com: Accept, Confirm pickup, Start delivery, Mark delivered.
6. (15s) Admin again: completed count and impact report. State one limitation.

# Interview preparation
**Architecture:** the browser sends a request to a Flask route (`routes/`), which uses SQLite and the algorithm files (`services/`), then fills a Jinja template.

**Database:** a donor has many donations; a recipient has many requests. An allocation links one donation to one request with a quantity. Each allocation has one delivery, handled by at most one volunteer.

**FairMatch (greedy):** sort requests by urgency, then age. For each, take from compatible food with the nearest deadline, using min(needed, available). Greedy is fast and easy to explain, but not guaranteed optimal. "Fair" here means urgency and waiting order; it does not look at past allocations. Time: O(r log r + d log d + r*d). A transaction makes all updates succeed or none.

**Rescue Radar:** `heapq` is a min-heap, so the smallest tuple (deadline, expiry, negative quantity) comes out first. Push and pop are O(log n); ranking all is O(n log n). Plain sorting would also work for a full list; a heap pays off when you repeatedly need only the next item. It is rebuilt on each page load, so it is never stale.

**Volunteer Dispatch:** Haversine gives straight-line distance on a sphere. Score = km + 5 per active delivery. Without coordinates it uses 5 (same area) or 20. These weights are our own choice. Time: O(v log v), plus the workload query.

**Data structures:** lists (ranked results), dictionaries (rows, delivery steps), sets (pairs already allocated), tuples (heap keys).

**Security:** hashed passwords, session login, role checks, CSRF tokens, parameterised values, database constraints, no public admin registration.

**Challenges:** preventing double allocation (transaction, unique pair, remaining quantity) and allowing only valid delivery steps (the `STEPS` table).
