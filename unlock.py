
import sqlite3
from pathlib import Path

db_path = Path(__file__).resolve().parent / "database.db"

conn = sqlite3.connect(db_path)

conn.execute("""
    UPDATE users
    SET failed_attempts = 0,
        locked = 0
    WHERE username = 'student'
""")

conn.commit()

user = conn.execute("""
    SELECT username, failed_attempts, locked
    FROM users
    WHERE username = 'student'
""").fetchone()

conn.close()

print("Account details:", user)

if user and user[2] == 0:
    print("SUCCESS: Student account unlocked!")
else:
    print("Student account was not found or remains locked.")
