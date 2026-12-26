import sqlite3
from database import DB_PATH

connection = sqlite3.connect(DB_PATH)

tables = connection.execute(
    "SELECT name FROM sqlite_master"
    " WHERE type=?",
    ("table",)
).fetchall()

print("Database tables:")
for table in tables:
    print("-", table[0])

connection.close()
