"""Start the Taxi Booking System."""
from tkinter import messagebox
from app.database import Database
from app.repository import Repository
from app.services import RideService
from app.views import TaxiApp


def main():
    database = Database()
    app = TaxiApp(Repository(database), None)
    app.ride_service = RideService(app.repository)
    if not database.ping():
        messagebox.showwarning(
            "Database connection",
            "Could not connect to MySQL. Run database.sql in MySQL Workbench, "
            "install the packages in requirements.txt, and check the connection values in app/config.py."
        )
    app.mainloop()


if __name__ == "__main__":
    main()
