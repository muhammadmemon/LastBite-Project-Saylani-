import os, sqlite3, tempfile, unittest
from app import create_app
from database.db import get_db
from database.seed import seed_data, PASSWORD
from services.fairmatch import run_fairmatch
from services.rescue_radar import rank
from services.volunteer_dispatch import recommend

class AppTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "DATABASE": os.path.join(self.tmp.name, "t.db")})
        with self.app.app_context():
            seed_data()
        self.c = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def sql(self, q):
        with self.app.app_context():
            return [tuple(r) for r in get_db().execute(q)]

    def login(self, who):
        return self.c.post("/login", data={"email": who+"@example.com", "password": PASSWORD})

    def match(self):
        with self.app.app_context():
            return run_fairmatch()

    def test_register_login_logout_and_no_public_admin(self):
        d = dict(name="T", email="t@example.com", password="Secret123", location="X", role="admin")
        self.c.post("/register", data=d)
        self.assertEqual(self.sql("SELECT * FROM users WHERE email='t@example.com'"), [])
        d["role"] = "donor"
        self.c.post("/register", data=d)
        self.assertNotEqual(self.sql("SELECT password_hash FROM users WHERE email='t@example.com'")[0][0], "Secret123")
        self.assertEqual(self.c.post("/login", data=d).location, "/dashboard")
        self.c.post("/logout")
        self.assertEqual(self.c.get("/donor").status_code, 302)

    def test_roles_and_pages_render(self):
        for p in ("/", "/login", "/register", "/static/css/style.css", "/static/js/charts.js"):
            self.assertEqual(self.c.get(p).status_code, 200, p)
        for who, own in [("admin","/admin"),("donor","/donor"),("recipient","/recipient"),("volunteer","/volunteer")]:
            self.login(who)
            self.assertEqual(self.c.get(own).status_code, 200)
            for other in {"/admin","/donor","/recipient","/volunteer"} - {own}:
                self.assertEqual(self.c.get(other).status_code, 403)
        self.assertEqual(self.c.post("/admin/fairmatch").status_code, 403)
        self.login("donor"); self.assertEqual(self.c.get("/donation/new").status_code, 200)
        self.login("recipient"); self.assertEqual(self.c.get("/request/new").status_code, 200)

    def test_forms_validate_and_edit(self):
        self.login("donor")
        d = dict(food_name="Milk", category="Dairy", quantity="-1", unit="litres", expiry_date="2099-01-02",
                 collection_deadline="2099-01-01T10:00", location="X")
        self.c.post("/donation/new", data=d)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM donations")[0][0], 3)
        d["quantity"] = "5"
        self.c.post("/donation/new", data=d)
        self.assertEqual(self.c.get("/donation/4/edit").status_code, 200)
        self.c.post("/donation/4/edit", data={**d, "quantity": "6"})
        self.assertEqual(self.sql("SELECT quantity FROM donations WHERE id=4")[0][0], 6)
        self.login("recipient")
        self.c.post("/request/new", data=dict(category="Dairy", quantity="2", unit="litres", people_count="3", urgency="2", location="X"))
        self.assertEqual(self.sql("SELECT COUNT(*) FROM requests")[0][0], 5)

    def test_fairmatch(self):
        self.assertEqual(self.match(), [(1,1,25), (1,2,15), (2,3,10)])
        self.assertEqual(self.sql("SELECT remaining_quantity FROM donations ORDER BY id"), [(0,), (15,), (30,)])
        self.assertEqual(self.sql("SELECT remaining_quantity FROM requests ORDER BY id"), [(0,), (15,), (0,), (20,)])
        self.assertEqual(self.match(), [])
        self.assertEqual(self.sql("PRAGMA foreign_key_check"), [])
        with self.assertRaises(sqlite3.IntegrityError):
            self.sql("INSERT INTO deliveries(allocation_id) VALUES(999)")

    def test_radar(self):
        with self.app.app_context():
            ranked = rank(get_db().execute("SELECT * FROM donations").fetchall())
        self.assertEqual([d["id"] for d in ranked], [1, 2])

    def test_dispatch(self):
        pickup = {"latitude": 24.93, "longitude": 67.08, "location": "North Block"}
        with self.app.app_context():
            first = recommend(get_db(), pickup)
            self.assertEqual(first[0]["name"], "Ali Demo")
            self.assertIn("km", first[0]["basis"])
            self.assertIn("fallback", first[1]["basis"])
            get_db().execute("UPDATE users SET availability=0 WHERE id=6")
            self.assertEqual([v["id"] for v in recommend(get_db(), pickup)], [7])

    def test_delivery_workflow(self):
        self.match()
        self.login("admin")
        self.c.post("/admin/assign/1", data={"volunteer_id": 6})
        with self.app.app_context():
            v = recommend(get_db(), {"latitude": None, "longitude": None, "location": "North Block"})
        self.assertEqual([x["workload"] for x in v if x["id"] == 6], [1])
        self.login("volunteer2")
        self.assertEqual(self.c.post("/delivery/1/accept").status_code, 403)
        self.login("volunteer")
        self.assertEqual(self.c.post("/delivery/1/complete").status_code, 400)
        for a in ("accept", "collect", "start", "complete"):
            self.assertEqual(self.c.post(f"/delivery/1/{a}").status_code, 302)
        self.assertEqual(self.sql("SELECT status FROM allocations WHERE id=1"), [("completed",)])
        self.assertEqual(self.sql("SELECT status FROM requests WHERE id=1"), [("fulfilled",)])
        for p in ("/volunteer",):
            self.assertEqual(self.c.get(p).status_code, 200)
        self.login("admin")
        self.assertEqual(self.c.get("/admin").status_code, 200)

if __name__ == "__main__":
    unittest.main()
