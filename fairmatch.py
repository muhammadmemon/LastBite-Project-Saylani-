"""Greedy matching. Sorting costs O(r log r + d log d); matching costs O(r*d) at worst."""
from datetime import datetime
from database.db import transaction

def eligible(d, now=None):
    now = now or datetime.now()
    return (d["status"] in ("approved",) and d["remaining_quantity"] > 0
            and datetime.fromisoformat(d["collection_deadline"]) > now
            and d["expiry_date"] >= now.date().isoformat())

def run_fairmatch():
    made = []
    with transaction() as db:
        donations = [dict(x) for x in db.execute("SELECT * FROM donations WHERE status='approved'")]
        donations = sorted(filter(eligible, donations), key=lambda d: (d["collection_deadline"], d["expiry_date"], d["id"]))
        requests = db.execute("SELECT * FROM requests WHERE remaining_quantity>0 ORDER BY urgency DESC, created_at, id").fetchall()
        used = {tuple(x) for x in db.execute("SELECT donation_id,request_id FROM allocations")}
        for r in requests:
            need = r["remaining_quantity"]
            for d in donations:
                if need <= 0:
                    break
                if (d["category"], d["unit"]) != (r["food_category"], r["unit"]) or d["remaining_quantity"] <= 0 or (d["id"], r["id"]) in used:
                    continue
                amount = round(min(need, d["remaining_quantity"]), 2)
                need = round(need - amount, 2)
                d["remaining_quantity"] = round(d["remaining_quantity"] - amount, 2)
                a = db.execute("INSERT INTO allocations(donation_id,request_id,allocated_quantity) VALUES(?,?,?)", (d["id"], r["id"], amount)).lastrowid
                db.execute("INSERT INTO deliveries(allocation_id) VALUES(?)", (a,))
                db.execute("UPDATE donations SET remaining_quantity=?, status=? WHERE id=?",
                           (d["remaining_quantity"], "approved" if d["remaining_quantity"] else "allocated", d["id"]))
                db.execute("UPDATE requests SET remaining_quantity=?, status=? WHERE id=?", (need, "partial" if need else "allocated", r["id"]))
                made.append((d["id"], r["id"], amount))
    return made
