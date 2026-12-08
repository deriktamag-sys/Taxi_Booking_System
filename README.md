# Taxi Booking System

A desktop student project built with Python, Tkinter, MySQL, bcrypt, and Pillow. The application uses the supplied GoCab login background and `Images/Map.png`. Route distances are predefined, shortest routes use Dijkstra's algorithm, and fares are Rs. 100 per kilometre. The map and online payment option are simulations; the program does not use live GPS or a real payment gateway.

## Project layout

- `main.py` — starts the Tkinter application
- `app/` — settings, MySQL connection and repository, password utilities, fare/route service, and role-based screens
- `Images/background.png` — login and registration background, also used in the customer home banner
- `Images/Map.png` — booking map image
- `database.sql` — MySQL schema and route/admin seed data
- `requirements.txt` — Python packages
- `archive/` — earlier UI/database prototypes; these are not used by `main.py`

## Setup

1. In MySQL Workbench, open and execute `database.sql`. It creates or uses the `taxi_booking_system` schema and supporting tables. It does not drop existing tables or customer data.
2. Install the dependencies from a terminal opened in this project folder:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Check the connection values in `app/config.py`: MySQL host, username, password, and database name. The app uses the same connection settings as the project currently has. Keep the password private.
4. Start the application:

   ```powershell
   python main.py
   ```

The app is a Tkinter desktop application, not a browser-based web app.

## Roles and features

- **Customer:** register or sign in by phone, book an immediate or scheduled ride, view/cancel eligible bookings, update a profile/password, rate a completed ride, pay by cash or simulated online payment, and view/download a text receipt.
- **Driver:** register or sign in by phone, view and accept/reject ride offers, start/complete a ride, and view vehicle/profile details, earnings, and average rating.
- **Admin:** sign in with an account created by SQL, view users/drivers/bookings, add or remove drivers, update ride status, and view totals and recorded revenue.

New passwords are hashed with bcrypt. The password helper also recognizes existing PBKDF2 hashes so accounts created by the earlier version can continue signing in. An existing password hash is not changed simply by installing this version.

## Demo administrator

The SQL seed creates a demo admin account because admin registration is disabled in the application. Its email and classroom-demo password are documented in `database.sql`. Use the account only for the project demonstration.

## Route and fare rules

The route edges and distances in `database.sql` are treated as two-way connections. Dijkstra's algorithm selects the shortest path between the chosen locations. The fare is calculated as `shortest distance × Rs. 100`. The values are the supplied project distances, not live map measurements.

After confirmation, the application offers the booking to all currently available drivers matching the selected vehicle type. The first matching driver to accept is assigned the ride, and the remaining offers expire. If a driver rejects it, the other matching drivers can still accept. When a matching driver opens or refreshes the dashboard, pending bookings are also checked so eligible drivers can see outstanding requests. The customer's booking page displays the saved status and an in-app arrival message after the driver accepts.

## OOP concepts in this application

- **Encapsulation:** `Repository` keeps MySQL queries and data persistence separate from the screens; `RideService` owns route and fare rules.
- **Abstraction:** screens call repository and service methods without needing to manage SQL or shortest-path details directly.
- **Inheritance:** `CustomerHome`, `BookingPage`, `HistoryPage`, `ProfilePage`, `PaymentPage`, `DriverPage`, and `AdminPage` inherit shared behavior from `BasePage`.
- **Polymorphism:** page-specific theme behavior can extend the shared `apply_theme` method, while navigation works with different page classes through the same interface.


