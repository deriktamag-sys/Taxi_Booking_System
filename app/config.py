"""Application settings and the demo route network."""
import os

APP_TITLE = "Taxi Booking System"
DB_NAME = os.getenv("TAXI_DB_NAME", "taxi_booking_system")
DB_HOST = os.getenv("TAXI_DB_HOST", "localhost")
DB_USER = os.getenv("TAXI_DB_USER", "root")
DB_PASSWORD = os.getenv("TAXI_DB_PASSWORD", "something.ios123")
FARE_PER_KM = 100

# These are the user-provided simulated road distances, in kilometres.
ROUTES = [
    ("Bhaisepati", "Khokhana", 5),
    ("Bhaisepati", "Nakkhu", 1),
    ("Nakkhu", "Khokhana", 6),
    ("Nakkhu", "Pulchowk", 3),
    ("Bhaisepati", "Pulchowk", 4),
    ("Khokhana", "Pulchowk", 9),
    ("Thapathali", "Pulchowk", 3),
    ("Nakkhu", "Thapathali", 6),
    ("Bhaisepati", "Thapathali", 7),
    ("Khokhana", "Thapathali", 12),
    ("Baneshwor", "Thapathali", 5),
    ("Pulchowk", "Baneshwor", 8),
    ("Nakkhu", "Baneshwor", 11),
    ("Bhaisepati", "Baneshwor", 12),
    ("Khokhana", "Baneshwor", 17),
]
PLACES = sorted({place for a, b, _ in ROUTES for place in (a, b)})
VEHICLE_TYPES = ("2 Wheeler", "4 Wheeler")
