"""Ranks available volunteers: O(v log v). Lower score is better."""
from math import asin, cos, radians, sin, sqrt

def haversine(a, b, c, d):
    a, b, c, d = map(radians, (a, b, c, d))
    return 12742 * asin(sqrt(sin((c-a)/2)**2 + cos(a)*cos(c)*sin((d-b)/2)**2))

def recommend(db, pickup):
    rows = db.execute("""SELECT u.*, (SELECT COUNT(*) FROM deliveries x WHERE x.volunteer_id=u.id
        AND x.delivery_status NOT IN('delivered','unassigned')) workload
        FROM users u WHERE role='volunteer' AND availability=1 AND active=1""").fetchall()
    result = []
    for v in rows:
        if None not in (v["latitude"], v["longitude"], pickup["latitude"], pickup["longitude"]):
            km = haversine(v["latitude"], v["longitude"], pickup["latitude"], pickup["longitude"])
            score, basis = km, f"{km:.1f} km straight line to pickup"
        else:
            same = v["location"].strip().lower() == pickup["location"].strip().lower()
            score, basis = (5 if same else 20), "Service-area fallback: " + ("same area" if same else "different area")
        result.append({"id": v["id"], "name": v["name"], "workload": v["workload"], "basis": basis, "score": score + 5*v["workload"]})
    return sorted(result, key=lambda x: (x["score"], x["id"]))
