import math
from datetime import date, datetime
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from database.db import get_db, transaction
from routes.auth import coords, role_required
from services.fairmatch import run_fairmatch
from services.rescue_radar import rank
from services.volunteer_dispatch import recommend

bp = Blueprint("portal", __name__)
CATEGORIES = ["Bakery", "Produce", "Cooked meals", "Dry goods", "Dairy"]
UNITS = ["kg", "portions", "pieces", "packs", "litres"]
STEPS = {("assigned","accept"):"accepted", ("accepted","collect"):"picked_up",
         ("picked_up","start"):"in_transit", ("in_transit","complete"):"delivered", ("assigned","reject"):"unassigned"}
DELIVERIES = """SELECT v.*, a.allocated_quantity qty, d.food_name, d.unit, d.location pickup, d.latitude, d.longitude,
 r.location dropoff, d.donor_id, r.recipient_id, d.collection_deadline, u.name volunteer
 FROM deliveries v JOIN allocations a ON a.id=v.allocation_id JOIN donations d ON d.id=a.donation_id
 JOIN requests r ON r.id=a.request_id LEFT JOIN users u ON u.id=v.volunteer_id"""

def rows(sql, *args):
    return get_db().execute(sql, args).fetchall()

@bp.get("/dashboard")
@role_required()
def dashboard():
    return redirect(url_for("portal." + g.user["role"]))

def page(**data):
    return render_template("dashboard.html", categories=CATEGORIES, **data)

@bp.get("/donor")
@role_required("donor")
def donor():
    uid = g.user["id"]
    don = rows("SELECT * FROM donations WHERE donor_id=? ORDER BY id DESC", uid)
    left = {}
    for d in don:
        if d["status"] in ("pending", "approved"):
            left[d["unit"]] = left.get(d["unit"], 0) + d["remaining_quantity"]
    stats = {"Total donations": len(don), "Active donations": sum(d["status"] not in ("completed","rejected") for d in don),
             "Completed": sum(d["status"] == "completed" for d in don),
             "Unallocated food": ", ".join(f"{v:g} {k}" for k, v in left.items()) or 0}
    return page(stats=stats, donations=don, deliveries=rows(DELIVERIES+" WHERE d.donor_id=?", uid))

@bp.get("/recipient")
@role_required("recipient")
def recipient():
    uid = g.user["id"]
    req = rows("SELECT * FROM requests WHERE recipient_id=? ORDER BY id DESC", uid)
    left = {}
    for r in req:
        left[r["unit"]] = left.get(r["unit"], 0) + r["remaining_quantity"]
    stats = {"Total requests": len(req), "Active": sum(r["status"] != "fulfilled" for r in req),
             "Fulfilled": sum(r["status"] == "fulfilled" for r in req),
             "Still needed": ", ".join(f"{v:g} {k}" for k, v in left.items() if v) or 0}
    return page(stats=stats, requests=req, deliveries=rows(DELIVERIES+" WHERE r.recipient_id=?", uid))

@bp.get("/volunteer")
@role_required("volunteer")
def volunteer():
    mine = rows(DELIVERIES+" WHERE v.volunteer_id=? ORDER BY v.id DESC", g.user["id"])
    stats = {"Assigned": sum(x["delivery_status"] == "assigned" for x in mine),
             "Pending pickups": sum(x["delivery_status"] == "accepted" for x in mine),
             "On the road": sum(x["delivery_status"] in ("picked_up","in_transit") for x in mine),
             "Completed": sum(x["delivery_status"] == "delivered" for x in mine),
             "Availability": "Available" if g.user["availability"] else "Unavailable"}
    return page(stats=stats, deliveries=mine)

@bp.get("/admin")
@role_required("admin")
def admin():
    count = lambda sql: rows(sql)[0][0]
    stats = {"Users": count("SELECT COUNT(*) FROM users")}
    for role in ("donor", "recipient", "volunteer"):
        stats[role.title()+"s"] = count(f"SELECT COUNT(*) FROM users WHERE role='{role}'")
    stats.update({"Donations": count("SELECT COUNT(*) FROM donations"), "Requests": count("SELECT COUNT(*) FROM requests"),
      "Fulfilled requests": count("SELECT COUNT(*) FROM requests WHERE status='fulfilled'"),
      "Pending deliveries": count("SELECT COUNT(*) FROM deliveries WHERE delivery_status!='delivered'"),
      "Completed deliveries": count("SELECT COUNT(*) FROM deliveries WHERE delivery_status='delivered'")})
    totals = rows("""SELECT unit, SUM(quantity) donated,
      SUM(CASE WHEN status='approved' THEN remaining_quantity ELSE 0 END) available,
      SUM((SELECT COALESCE(SUM(allocated_quantity),0) FROM allocations a WHERE a.donation_id=d.id)) allocated,
      SUM((SELECT COALESCE(SUM(allocated_quantity),0) FROM allocations a WHERE a.donation_id=d.id AND a.status='completed')) delivered
      FROM donations d GROUP BY unit""")
    deliveries = rows(DELIVERIES+" ORDER BY v.id DESC")
    choices = {x["id"]: recommend(get_db(), {"latitude": x["latitude"], "longitude": x["longitude"], "location": x["pickup"]})
               for x in deliveries if x["delivery_status"] == "unassigned"}
    return page(stats=stats, totals=totals, deliveries=deliveries, choices=choices,
      donations=rows("SELECT * FROM donations ORDER BY id DESC"), requests=rows("SELECT * FROM requests ORDER BY id DESC"),
      radar=rank(rows("SELECT * FROM donations")), users=rows("SELECT * FROM users WHERE role!='admin'"),
      chart=[list(x) for x in rows("SELECT category, COUNT(*) FROM donations GROUP BY category ORDER BY 2 DESC")])

@bp.route("/donation/new", methods=["GET", "POST"], defaults={"item": None, "kind": "donation"})
@bp.route("/donation/<int:item>/edit", methods=["GET", "POST"], defaults={"kind": "donation"})
@bp.route("/request/new", methods=["GET", "POST"], defaults={"item": None, "kind": "request"})
@role_required("donor", "recipient")
def form(item, kind):
    if g.user["role"] != ("donor" if kind == "donation" else "recipient"):
        abort(403)
    old = None
    if item:
        found = rows("SELECT * FROM donations WHERE id=? AND donor_id=? AND status='pending'", item, g.user["id"])
        old = found[0] if found else abort(404)
    if request.method == "POST":
        f = request.form
        try:
            qty, loc, cat, unit = float(f["quantity"]), f["location"].strip(), f["category"], f["unit"]
            if not (math.isfinite(qty) and 0 < qty <= 100000 and loc and cat in CATEGORIES and unit in UNITS):
                raise ValueError
            lat, lon = coords(f)
            if kind == "donation":
                expiry, deadline = date.fromisoformat(f["expiry_date"]), datetime.fromisoformat(f["collection_deadline"])
                name = f["food_name"].strip()
                if not name or deadline <= datetime.now() or deadline.date() > expiry:
                    raise ValueError
                values = (name, cat, qty, qty, unit, expiry.isoformat(), f["collection_deadline"], loc, lat, lon)
                if item:
                    get_db().execute("""UPDATE donations SET food_name=?,category=?,quantity=?,remaining_quantity=?,unit=?,
                      expiry_date=?,collection_deadline=?,location=?,latitude=?,longitude=? WHERE id=? AND status='pending'""", (*values, item))
                else:
                    get_db().execute("""INSERT INTO donations(food_name,category,quantity,remaining_quantity,unit,expiry_date,
                      collection_deadline,location,latitude,longitude,donor_id) VALUES(?,?,?,?,?,?,?,?,?,?,?)""", (*values, g.user["id"]))
            else:
                people, urgency = int(f["people_count"]), int(f["urgency"])
                if people < 1 or urgency not in (1, 2, 3):
                    raise ValueError
                get_db().execute("""INSERT INTO requests(recipient_id,food_category,quantity,remaining_quantity,unit,people_count,
                  urgency,location,latitude,longitude) VALUES(?,?,?,?,?,?,?,?,?,?)""", (g.user["id"], cat, qty, qty, unit, people, urgency, loc, lat, lon))
            flash("Saved.")
            return redirect(url_for("portal.dashboard"))
        except (KeyError, ValueError):
            flash("Check your entries. Quantities must be positive, and the collection deadline must be in the future and on or before the expiry date.")
    return render_template("form.html", kind=kind, old=request.form or old, categories=CATEGORIES, units=UNITS)

def back(message):
    flash(message)
    return redirect(url_for("portal.dashboard"))

@bp.post("/admin/review/<int:item>/<action>")
@role_required("admin")
def review(item, action):
    if action not in ("approved", "rejected"):
        abort(400)
    n = get_db().execute("UPDATE donations SET status=? WHERE id=? AND status='pending'", (action, item)).rowcount
    return back(f"Donation {action}." if n else "That donation was already reviewed.")

@bp.post("/admin/fairmatch")
@role_required("admin")
def fairmatch():
    made = run_fairmatch()
    return back("; ".join(f"Donation {d} to request {r}: {q:g}" for d, r, q in made) or "No new compatible matches.")

@bp.post("/admin/assign/<int:item>")
@role_required("admin")
def assign(item):
    with transaction() as db:
        x = db.execute(DELIVERIES+" WHERE v.id=?", (item,)).fetchone() or abort(404)
        allowed = [c["id"] for c in recommend(db, {"latitude": x["latitude"], "longitude": x["longitude"], "location": x["pickup"]})]
        vid = request.form.get("volunteer_id", type=int)
        if x["delivery_status"] != "unassigned" or vid not in allowed:
            abort(400)
        db.execute("UPDATE deliveries SET volunteer_id=?, delivery_status='assigned', assigned_at=CURRENT_TIMESTAMP WHERE id=?", (vid, item))
    return back("Volunteer assigned.")

@bp.post("/admin/user/<int:item>")
@role_required("admin")
def toggle_user(item):
    get_db().execute("UPDATE users SET active=1-active WHERE id=? AND role!='admin'", (item,))
    return back("Account updated.")

@bp.post("/volunteer/availability")
@role_required("volunteer")
def availability():
    get_db().execute("UPDATE users SET availability=1-availability WHERE id=?", (g.user["id"],))
    return back("Availability updated.")

@bp.post("/delivery/<int:item>/<action>")
@role_required("volunteer")
def update_delivery(item, action):
    with transaction() as db:
        x = db.execute("SELECT * FROM deliveries WHERE id=?", (item,)).fetchone() or abort(404)
        if x["volunteer_id"] != g.user["id"]:
            abort(403)
        new = STEPS.get((x["delivery_status"], action)) or abort(400)
        db.execute("UPDATE deliveries SET delivery_status=? WHERE id=?", (new, item))
        if new == "unassigned":
            db.execute("UPDATE deliveries SET volunteer_id=NULL, assigned_at=NULL WHERE id=?", (item,))
        if new == "picked_up":
            db.execute("UPDATE deliveries SET pickup_status='collected' WHERE id=?", (item,))
        if new == "delivered":
            db.execute("UPDATE deliveries SET completed_at=CURRENT_TIMESTAMP WHERE id=?", (item,))
            a = db.execute("SELECT * FROM allocations WHERE id=?", (x["allocation_id"],)).fetchone()
            db.execute("UPDATE allocations SET status='completed' WHERE id=?", (a["id"],))
            for table, key, done in (("donations","donation_id","completed"), ("requests","request_id","fulfilled")):
                db.execute(f"""UPDATE {table} SET status=? WHERE id=? AND remaining_quantity=0 AND NOT EXISTS
                  (SELECT 1 FROM allocations WHERE {key}=? AND status!='completed')""", (done, a[key], a[key]))
    return back("Delivery updated.")
