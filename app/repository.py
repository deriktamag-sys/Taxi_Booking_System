"""Database repository: SQL reads/writes are kept out of the Tkinter screens."""
from datetime import datetime
from uuid import uuid4
from mysql.connector import Error
from app.database import Database


class Repository:
    def __init__(self, database=None):
        self.database = database or Database()

    def _run(self, sql, params=(), fetch=None, commit=False):
        connection = self.database.connect()
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(sql, params)
            result = cursor.fetchall() if fetch == "all" else cursor.fetchone() if fetch == "one" else cursor.lastrowid
            if commit:
                connection.commit()
            return result
        except Exception:
            if commit:
                connection.rollback()
            raise
        finally:
            connection.close()

    def register_customer(self, full_name, phone, email, password_hash, address=""):
        connection = self.database.connect()
        try:
            cur = connection.cursor()
            cur.execute("INSERT INTO users(full_name,phone,email,address,password_hash) VALUES(%s,%s,%s,%s,%s)",
                        (full_name, phone, email, address or None, password_hash))
            user_id = cur.lastrowid
            cur.execute("INSERT INTO customers(user_id) VALUES(%s)", (user_id,))
            connection.commit()
            return user_id
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def register_driver(self, full_name, phone, email, password_hash, licence, vehicle_name, vehicle_number, vehicle_type, photo_path=""):
        connection = self.database.connect()
        try:
            cur = connection.cursor()
            cur.execute("INSERT INTO users(full_name,phone,email,password_hash) VALUES(%s,%s,%s,%s)",
                        (full_name, phone, email, password_hash))
            user_id = cur.lastrowid
            cur.execute("""INSERT INTO drivers(user_id,licence_number,photo_path,vehicle_name,vehicle_number,vehicle_type)
                           VALUES(%s,%s,%s,%s,%s,%s)""",
                        (user_id, licence, photo_path or None, vehicle_name, vehicle_number, vehicle_type))
            connection.commit()
            return user_id
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def authenticate(self, role, identifier):
        if role == "Admin":
            return self._run("SELECT admin_id AS id, full_name, email, password_hash FROM admins WHERE email=%s",
                             (identifier.strip().lower(),), "one")
        field = "phone" if role in ("Customer", "Driver") else "email"
        row = self._run(f"SELECT user_id AS id,full_name,email,phone,password_hash FROM users WHERE {field}=%s",
                        (identifier.strip(),), "one")
        if not row:
            return None
        table = "customers" if role == "Customer" else "drivers"
        related = self._run(f"SELECT user_id FROM {table} WHERE user_id=%s", (row["id"],), "one")
        return row if related else None

    def get_locations(self):
        return [r["name"] for r in self._run("SELECT name FROM locations ORDER BY name", fetch="all")]

    def get_routes(self):
        return self._run("""SELECT a.name AS a,b.name AS b,r.distance_km
                           FROM routes r JOIN locations a ON a.location_id=r.from_location_id
                           JOIN locations b ON b.location_id=r.to_location_id""", fetch="all")

    def save_quote(self, customer_id, pickup, destination, vehicle_type, schedule, ride_time, distance, fare, booking_id=None):
        connection = self.database.connect()
        try:
            cur = connection.cursor(dictionary=True)
            cur.execute("SELECT location_id FROM locations WHERE name=%s", (pickup,))
            a = cur.fetchone()
            cur.execute("SELECT location_id FROM locations WHERE name=%s", (destination,))
            b = cur.fetchone()
            if not a or not b:
                raise ValueError("Choose locations listed on the simulated map.")
            if booking_id:
                cur.execute("""UPDATE bookings SET pickup_location_id=%s,destination_location_id=%s,
                    vehicle_type=%s,ride_schedule=%s,ride_time=%s,distance_km=%s,fare=%s,status='quoted'
                    WHERE booking_id=%s AND customer_id=%s AND status='quoted'""",
                    (a["location_id"], b["location_id"], vehicle_type, schedule, ride_time, distance, fare, booking_id, customer_id))
                if cur.rowcount:
                    connection.commit()
                    return booking_id
            cur.execute("""INSERT INTO bookings(customer_id,pickup_location_id,destination_location_id,
                vehicle_type,ride_schedule,ride_time,distance_km,fare,status)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,'quoted')""",
                (customer_id, a["location_id"], b["location_id"], vehicle_type, schedule, ride_time, distance, fare))
            new_id = cur.lastrowid
            connection.commit()
            return new_id
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _offer_available_drivers(self, cur, booking_id, vehicle_type):
        cur.execute("""SELECT d.driver_id FROM drivers d
            LEFT JOIN booking_offers o ON o.driver_id=d.driver_id AND o.booking_id=%s
            WHERE d.availability='available' AND d.vehicle_type=%s AND o.offer_id IS NULL
            ORDER BY d.driver_id""", (booking_id, vehicle_type))
        driver_ids = [row[0] for row in cur.fetchall()]
        for driver_id in driver_ids:
            cur.execute("INSERT INTO booking_offers(booking_id,driver_id,status) VALUES(%s,%s,'offered')",
                        (booking_id, driver_id))
        if driver_ids:
            cur.execute("UPDATE bookings SET status='searching' WHERE booking_id=%s", (booking_id,))
        else:
            cur.execute("UPDATE bookings SET status='no_driver' WHERE booking_id=%s", (booking_id,))
        return driver_ids

    def _ensure_driver_has_pending_offers(self, driver_id):
        connection = self.database.connect()
        try:
            cur = connection.cursor()
            cur.execute("SELECT vehicle_type,availability FROM drivers WHERE driver_id=%s", (driver_id,))
            driver = cur.fetchone()
            if not driver or driver[1] != "available":
                return
            cur.execute("""INSERT IGNORE INTO booking_offers(booking_id,driver_id,status)
                SELECT b.booking_id,%s,'offered' FROM bookings b
                WHERE b.vehicle_type=%s AND b.status IN ('pending','searching','no_driver')
                AND NOT EXISTS (SELECT 1 FROM booking_offers o
                    WHERE o.booking_id=b.booking_id AND o.driver_id=%s)""",
                (driver_id, driver[0], driver_id))
            if cur.rowcount:
                cur.execute("UPDATE bookings SET status='searching' WHERE vehicle_type=%s AND status='no_driver' AND booking_id IN (SELECT booking_id FROM booking_offers WHERE driver_id=%s AND status='offered')", (driver[0], driver_id))
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def confirm_booking(self, booking_id, customer_id):
        connection = self.database.connect()
        try:
            cur = connection.cursor()
            cur.execute("SELECT vehicle_type,status FROM bookings WHERE booking_id=%s AND customer_id=%s", (booking_id, customer_id))
            booking = cur.fetchone()
            if not booking or booking[1] != "quoted":
                raise ValueError("Calculate the fare before confirming the booking.")
            cur.execute("UPDATE bookings SET status='pending' WHERE booking_id=%s", (booking_id,))
            offered = self._offer_available_drivers(cur, booking_id, booking[0])
            connection.commit()
            return offered
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def get_available_drivers(self, vehicle_type):
        return self._run("""SELECT d.driver_id,u.full_name,d.vehicle_name,d.vehicle_number,d.vehicle_type
            FROM drivers d JOIN users u ON u.user_id=d.user_id
            WHERE d.availability='available' AND d.vehicle_type=%s ORDER BY u.full_name""",
            (vehicle_type,), "all")

    def driver_id_for_user(self, user_id):
        row = self._run("SELECT driver_id FROM drivers WHERE user_id=%s", (user_id,), "one")
        return row["driver_id"] if row else None

    def get_driver_offers(self, driver_id):
        self._ensure_driver_has_pending_offers(driver_id)
        return self._run("""SELECT o.offer_id,b.booking_id,b.pickup_location_id,b.destination_location_id,
            p.name pickup,d.name destination,b.vehicle_type,b.distance_km,b.fare,b.ride_schedule,b.ride_time
            FROM booking_offers o JOIN bookings b ON b.booking_id=o.booking_id
            JOIN locations p ON p.location_id=b.pickup_location_id
            JOIN locations d ON d.location_id=b.destination_location_id
            WHERE o.driver_id=%s AND o.status='offered' AND b.status IN ('pending','searching')
            ORDER BY o.offered_at""", (driver_id,), "all")

    def get_driver_rides(self, driver_id):
        return self._run("""SELECT b.booking_id,p.name pickup,d.name destination,b.distance_km,b.fare,b.status,
            b.ride_schedule,b.ride_time,u.full_name customer_name
            FROM bookings b JOIN locations p ON p.location_id=b.pickup_location_id
            JOIN locations d ON d.location_id=b.destination_location_id JOIN users u ON u.user_id=b.customer_id
            WHERE b.driver_id=%s AND b.status NOT IN ('completed','cancelled') ORDER BY b.created_at DESC""",
            (driver_id,), "all")

    def respond_to_offer(self, offer_id, driver_id, accept):
        connection = self.database.connect()
        try:
            cur = connection.cursor()
            cur.execute("""SELECT o.booking_id,b.vehicle_type,b.status FROM booking_offers o JOIN bookings b ON b.booking_id=o.booking_id
                WHERE o.offer_id=%s AND o.driver_id=%s AND o.status='offered' FOR UPDATE""", (offer_id, driver_id))
            row = cur.fetchone()
            if not row:
                raise ValueError("This ride offer is no longer available.")
            booking_id, vehicle_type, booking_status = row
            if accept:
                if booking_status not in ("pending", "searching"):
                    raise ValueError("Another driver has already accepted this ride.")
                cur.execute("UPDATE booking_offers SET status='accepted',responded_at=NOW() WHERE offer_id=%s", (offer_id,))
                cur.execute("UPDATE bookings SET driver_id=%s,status='driver_arriving' WHERE booking_id=%s", (driver_id, booking_id))
                cur.execute("UPDATE drivers SET availability='busy' WHERE driver_id=%s", (driver_id,))
                cur.execute("UPDATE booking_offers SET status='expired',responded_at=NOW() WHERE booking_id=%s AND offer_id<>%s AND status='offered'", (booking_id, offer_id))
            else:
                cur.execute("UPDATE booking_offers SET status='rejected',responded_at=NOW() WHERE offer_id=%s", (offer_id,))
                cur.execute("SELECT COUNT(*) FROM booking_offers WHERE booking_id=%s AND status='offered'", (booking_id,))
                if cur.fetchone()[0] == 0:
                    cur.execute("UPDATE bookings SET status='no_driver' WHERE booking_id=%s", (booking_id,))
            connection.commit()
            return booking_id
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def update_ride_status(self, booking_id, driver_id, status):
        allowed = {"driver_arriving", "in_progress", "completed"}
        if status not in allowed:
            raise ValueError("Invalid driver ride status.")
        connection = self.database.connect()
        try:
            cur = connection.cursor()
            cur.execute("UPDATE bookings SET status=%s WHERE booking_id=%s AND driver_id=%s", (status, booking_id, driver_id))
            if cur.rowcount == 0:
                raise ValueError("Ride not found for this driver.")
            if status == "completed":
                cur.execute("UPDATE drivers SET availability='available' WHERE driver_id=%s", (driver_id,))
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def get_customer_bookings(self, customer_id):
        return self._run("""SELECT b.booking_id,b.created_at,p.name pickup,d.name destination,b.distance_km,b.fare,b.status,
            b.vehicle_type,b.driver_id,u.full_name driver_name
            FROM bookings b JOIN locations p ON p.location_id=b.pickup_location_id
            JOIN locations d ON d.location_id=b.destination_location_id
            LEFT JOIN drivers dr ON dr.driver_id=b.driver_id LEFT JOIN users u ON u.user_id=dr.user_id
            WHERE b.customer_id=%s ORDER BY b.created_at DESC""", (customer_id,), "all")

    def booking_detail(self, booking_id, customer_id=None):
        sql = """SELECT b.*,p.name pickup,d.name destination,u.full_name driver_name,
            dr.vehicle_name,dr.vehicle_number FROM bookings b
            JOIN locations p ON p.location_id=b.pickup_location_id
            JOIN locations d ON d.location_id=b.destination_location_id
            LEFT JOIN drivers dr ON dr.driver_id=b.driver_id LEFT JOIN users u ON u.user_id=dr.user_id
            WHERE b.booking_id=%s"""
        params = (booking_id,)
        if customer_id is not None:
            sql += " AND b.customer_id=%s"
            params += (customer_id,)
        return self._run(sql, params, "one")

    def profile(self, user_id):
        return self._run("SELECT user_id,full_name,phone,email,address,created_at FROM users WHERE user_id=%s", (user_id,), "one")

    def update_profile(self, user_id, full_name, phone, email, address):
        self._run("UPDATE users SET full_name=%s,phone=%s,email=%s,address=%s WHERE user_id=%s",
                  (full_name, phone, email, address or None, user_id), commit=True)

    def change_password(self, user_id, new_hash):
        self._run("UPDATE users SET password_hash=%s WHERE user_id=%s", (new_hash, user_id), commit=True)

    def completed_unpaid(self, customer_id):
        return self._run("""SELECT b.booking_id,b.fare,b.driver_id,p.name pickup,d.name destination
            FROM bookings b JOIN locations p ON p.location_id=b.pickup_location_id
            JOIN locations d ON d.location_id=b.destination_location_id
            LEFT JOIN payments pay ON pay.booking_id=b.booking_id
            WHERE b.customer_id=%s AND b.status='completed' AND pay.payment_id IS NULL ORDER BY b.created_at DESC""",
            (customer_id,), "all")

    def cancel_booking(self, booking_id, customer_id):
        connection = self.database.connect()
        try:
            cur = connection.cursor()
            cur.execute("SELECT status FROM bookings WHERE booking_id=%s AND customer_id=%s FOR UPDATE", (booking_id, customer_id))
            row = cur.fetchone()
            if not row or row[0] not in ("quoted", "pending", "searching", "no_driver"):
                raise ValueError("Only a ride that has not been accepted can be cancelled.")
            cur.execute("UPDATE bookings SET status='cancelled' WHERE booking_id=%s", (booking_id,))
            cur.execute("UPDATE booking_offers SET status='expired',responded_at=NOW() WHERE booking_id=%s AND status='offered'", (booking_id,))
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def save_rating(self, booking_id, customer_id, driver_id, stars, comment):
        self._run("INSERT INTO ratings(booking_id,customer_id,driver_id,stars,comment) VALUES(%s,%s,%s,%s,%s)",
                  (booking_id, customer_id, driver_id, stars, comment), commit=True)

    def record_payment(self, booking_id, amount, method):
        receipt = "TBS-" + uuid4().hex[:10].upper()
        self._run("INSERT INTO payments(booking_id,amount,method,status,receipt_number) VALUES(%s,%s,%s,'paid',%s)",
                  (booking_id, amount, method, receipt), commit=True)
        return receipt

    def payment_history(self, customer_id):
        return self._run("""SELECT pay.payment_id,pay.receipt_number,pay.paid_at,pay.amount,pay.method,b.booking_id,p.name pickup,d.name destination
            FROM payments pay JOIN bookings b ON b.booking_id=pay.booking_id
            JOIN locations p ON p.location_id=b.pickup_location_id JOIN locations d ON d.location_id=b.destination_location_id
            WHERE b.customer_id=%s ORDER BY pay.paid_at DESC""", (customer_id,), "all")

    def receipt_details(self, payment_id, customer_id):
        return self._run("""SELECT pay.payment_id,pay.receipt_number,pay.paid_at,pay.amount,pay.method,
            b.booking_id,b.distance_km,b.fare,b.created_at,p.name pickup,d.name destination,
            c.full_name customer_name,du.full_name driver_name
            FROM payments pay JOIN bookings b ON b.booking_id=pay.booking_id
            JOIN users c ON c.user_id=b.customer_id
            JOIN locations p ON p.location_id=b.pickup_location_id
            JOIN locations d ON d.location_id=b.destination_location_id
            LEFT JOIN drivers dr ON dr.driver_id=b.driver_id
            LEFT JOIN users du ON du.user_id=dr.user_id
            WHERE pay.payment_id=%s AND b.customer_id=%s""", (payment_id, customer_id), "one")

    def admin_users(self):
        return self._run("SELECT user_id,full_name,phone,email,created_at FROM users ORDER BY created_at DESC", fetch="all")

    def admin_drivers(self):
        return self._run("""SELECT d.driver_id,u.full_name,u.email,u.phone,d.licence_number,d.vehicle_name,
            d.vehicle_number,d.vehicle_type,d.availability FROM drivers d JOIN users u ON u.user_id=d.user_id
            ORDER BY u.full_name""", fetch="all")

    def admin_bookings(self):
        return self._run("""SELECT b.booking_id,b.created_at,c.full_name customer_name,p.name pickup,d.name destination,
            b.vehicle_type,b.distance_km,b.fare,b.status,du.full_name driver_name
            FROM bookings b JOIN users c ON c.user_id=b.customer_id
            JOIN locations p ON p.location_id=b.pickup_location_id JOIN locations d ON d.location_id=b.destination_location_id
            LEFT JOIN drivers dr ON dr.driver_id=b.driver_id LEFT JOIN users du ON du.user_id=dr.user_id
            ORDER BY b.created_at DESC""", fetch="all")

    def admin_revenue(self):
        row = self._run("SELECT COALESCE(SUM(amount),0) total FROM payments WHERE status='paid'", fetch="one")
        return row["total"]

    def admin_summary(self):
        return self._run("""SELECT
            (SELECT COUNT(*) FROM users) total_users,
            (SELECT COUNT(*) FROM drivers) total_drivers,
            (SELECT COUNT(*) FROM bookings) total_bookings,
            (SELECT COALESCE(SUM(amount),0) FROM payments WHERE status='paid') total_revenue""", fetch="one")

    def driver_profile_and_stats(self, driver_id):
        profile = self._run("""SELECT u.full_name,u.phone,u.email,u.address,u.created_at,
            d.licence_number,d.vehicle_name,d.vehicle_number,d.vehicle_type,d.availability
            FROM drivers d JOIN users u ON u.user_id=d.user_id WHERE d.driver_id=%s""", (driver_id,), "one")
        stats = self._run("""SELECT COALESCE(SUM(p.amount),0) earnings,COALESCE(AVG(r.stars),0) average_rating,
            COUNT(DISTINCT r.rating_id) rating_count
            FROM bookings b LEFT JOIN payments p ON p.booking_id=b.booking_id
            LEFT JOIN ratings r ON r.booking_id=b.booking_id WHERE b.driver_id=%s""", (driver_id,), "one")
        return profile, stats

    def add_driver_by_admin(self, full_name, phone, email, password_hash, licence, vehicle_name, vehicle_number, vehicle_type):
        return self.register_driver(full_name, phone, email, password_hash, licence, vehicle_name, vehicle_number, vehicle_type)

    def remove_driver(self, driver_id):
        self._run("DELETE FROM users WHERE user_id=(SELECT user_id FROM drivers WHERE driver_id=%s)", (driver_id,), commit=True)

    def admin_update_booking(self, booking_id, status):
        self._run("UPDATE bookings SET status=%s WHERE booking_id=%s", (status, booking_id), commit=True)
