import sqlite3

db = sqlite3.connect("database.db")

username = input("Enter admin username: ")

db.execute(
    """
    UPDATE users
    SET is_admin = 1
    WHERE username = ?
    """,
    (username,)
)

db.commit()

if db.total_changes > 0:
    print("User is now an admin!")
else:
    print("User not found!")

db.close()
