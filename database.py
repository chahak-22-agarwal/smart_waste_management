import sqlite3


def get_db():
    conn = sqlite3.connect("ecotrack.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT,
    points INTEGER DEFAULT 0,
    role TEXT DEFAULT 'citizen'
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS reports(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    lat REAL,
    lng REAL,
    notes TEXT,
    photo TEXT,
    status TEXT,
    created_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS bookings(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    contact_name TEXT,
    phone TEXT,
    pickup_location TEXT,
    pickup_date TEXT,
    time_slot TEXT,
    waste_type TEXT,
    truck_size TEXT,
    special TEXT,
    status TEXT DEFAULT 'Pending'
    )
    """)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully")
