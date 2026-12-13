import sqlite3
import threading
import json

class Database:
    def __init__(self, path):
        self.path = path
        self.lock = threading.RLock()
        with self.connect() as con:
            con.execute("""CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY, value TEXT NOT NULL
            )""")

    def connect(self):
        con = sqlite3.connect(self.path, timeout=30)
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA busy_timeout=30000")
        return con

    def get(self, key, default=None):
        with self.lock, self.connect() as con:
            row = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            if not row:
                return default
            try:
                return json.loads(row[0])
            except Exception:
                return row[0]

    def set(self, key, value):
        encoded = json.dumps(value, ensure_ascii=False)
        with self.lock, self.connect() as con:
            con.execute("INSERT INTO settings(key,value) VALUES(?,?) "
                        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                        (key, encoded))
            con.commit()

    def delete(self, key):
        with self.lock, self.connect() as con:
            con.execute("DELETE FROM settings WHERE key=?", (key,))
            con.commit()
