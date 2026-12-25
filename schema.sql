CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
 password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN('donor','recipient','volunteer','admin')),
 phone TEXT, location TEXT NOT NULL, latitude REAL, longitude REAL, availability INTEGER NOT NULL DEFAULT 1,
 active INTEGER NOT NULL DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS donations(id INTEGER PRIMARY KEY, donor_id INTEGER NOT NULL REFERENCES users(id),
 food_name TEXT NOT NULL, category TEXT NOT NULL, quantity REAL NOT NULL CHECK(quantity>0),
 remaining_quantity REAL NOT NULL CHECK(remaining_quantity>=0 AND remaining_quantity<=quantity),
 unit TEXT NOT NULL, expiry_date TEXT NOT NULL, collection_deadline TEXT NOT NULL, location TEXT NOT NULL,
 latitude REAL, longitude REAL, status TEXT NOT NULL DEFAULT 'pending', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY, recipient_id INTEGER NOT NULL REFERENCES users(id),
 food_category TEXT NOT NULL, quantity REAL NOT NULL CHECK(quantity>0),
 remaining_quantity REAL NOT NULL CHECK(remaining_quantity>=0 AND remaining_quantity<=quantity),
 unit TEXT NOT NULL, people_count INTEGER NOT NULL CHECK(people_count>0), urgency INTEGER NOT NULL CHECK(urgency BETWEEN 1 AND 3),
 location TEXT NOT NULL, latitude REAL, longitude REAL, status TEXT NOT NULL DEFAULT 'pending', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS allocations(id INTEGER PRIMARY KEY, donation_id INTEGER NOT NULL REFERENCES donations(id),
 request_id INTEGER NOT NULL REFERENCES requests(id), allocated_quantity REAL NOT NULL CHECK(allocated_quantity>0),
 status TEXT NOT NULL DEFAULT 'allocated', created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(donation_id,request_id));
CREATE TABLE IF NOT EXISTS deliveries(id INTEGER PRIMARY KEY, allocation_id INTEGER NOT NULL UNIQUE REFERENCES allocations(id),
 volunteer_id INTEGER REFERENCES users(id), pickup_status TEXT NOT NULL DEFAULT 'pending',
 delivery_status TEXT NOT NULL DEFAULT 'unassigned', assigned_at TEXT, completed_at TEXT);
CREATE INDEX IF NOT EXISTS ix_don ON donations(status,category);
CREATE INDEX IF NOT EXISTS ix_req ON requests(status,urgency);
CREATE INDEX IF NOT EXISTS ix_del ON deliveries(volunteer_id,delivery_status);
