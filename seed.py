import os
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
from database.db import get_db, init_db, transaction

PASSWORD = "Demo@12345"

def seed_data():
    init_db()
    if get_db().execute("SELECT 1 FROM users").fetchone():
        return False
    admin_pw = os.environ.get("ADMIN_PASSWORD") or PASSWORD
    people = [("Demo Admin","admin","Central Office",24.86,67.01),("Noor Bakery","donor","North Block",24.93,67.08),
      ("Green Basket Store","donor","Harbour Area",24.82,67.03),("Umeed Shelter","recipient","East Side",24.90,67.11),
      ("Roshni Community Kitchen","recipient","North Block",24.95,67.06),("Ali Demo","volunteer","North Block",24.92,67.07),
      ("Sara Demo","volunteer","East Side",None,None)]
    emails = ["admin","donor","donor2","recipient","recipient2","volunteer","volunteer2"]
    soon = lambda h: (datetime.now()+timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M")
    day = lambda d: (datetime.now()+timedelta(days=d)).strftime("%Y-%m-%d")
    with transaction() as db:
        for (name, role, loc, lat, lon), e in zip(people, emails):
            db.execute("INSERT INTO users(name,email,password_hash,role,phone,location,latitude,longitude) VALUES(?,?,?,?,?,?,?,?)",
              (name, e+"@example.com", generate_password_hash(admin_pw if role=="admin" else PASSWORD), role, "000-0000", loc, lat, lon))
        for d, name, cat, q, unit, h, st in [(2,"Fresh bread","Bakery",40,"pieces",30,"approved"),
          (3,"Mixed vegetables","Produce",25,"kg",72,"approved"),(2,"Chicken rice","Cooked meals",30,"portions",26,"pending")]:
            db.execute("""INSERT INTO donations(donor_id,food_name,category,quantity,remaining_quantity,unit,expiry_date,
              collection_deadline,location,latitude,longitude,status) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
              (d,name,cat,q,q,unit,day(5),soon(h),people[d-1][2],people[d-1][3],people[d-1][4],st))
        for r, cat, q, unit, n, u in [(4,"Bakery",25,"pieces",25,3),(5,"Bakery",30,"pieces",30,2),(5,"Produce",10,"kg",40,2),(4,"Cooked meals",20,"portions",20,3)]:
            db.execute("""INSERT INTO requests(recipient_id,food_category,quantity,remaining_quantity,unit,people_count,urgency,
              location,latitude,longitude) VALUES(?,?,?,?,?,?,?,?,?,?)""",
              (r,cat,q,q,unit,n,u,people[r-1][2],people[r-1][3],people[r-1][4]))
    return True

if __name__ == "__main__":
    from app import app
    with app.app_context():
        print("Demo data added." if seed_data() else "Data already exists; nothing changed.")
