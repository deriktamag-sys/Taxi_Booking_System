from database import connect_db

db = connect_db()

if db:
    print("Database is ready!!")
    db.close()