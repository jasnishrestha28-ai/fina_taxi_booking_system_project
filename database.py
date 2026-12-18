"""database.py - all MySQL access for the Taxi Booking System (pymysql).
"""
import hashlib
import hmac
import os

import pymysql

DB_NAME = "Taxi_Project"
DB_CONFIG = {
    "host": os.getenv("TAXI_DB_HOST", "localhost"),
    "user": os.getenv("TAXI_DB_USER", "root"),
    "password": os.getenv("TAXI_DB_PASSWORD", "Sohit123"),
    "port": int(os.getenv("TAXI_DB_PORT", "3307")),
    "charset": "utf8mb4",
}

ADMIN_EMAIL = "admin@taxi.com"
ADMIN_PASSWORD = "Admin@123"


# ---------------------------------------------------------------------------
# Password hashing (salted PBKDF2 - passwords are never stored in plain text)
# ---------------------------------------------------------------------------
def hash_password(password, salt=None):
    salt = salt or os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 100_000).hex()
    return f"{salt}${digest}"


def verify_password(password, stored):
    salt, digest = stored.split("$")
    return hmac.compare_digest(hash_password(password, salt).split("$")[1], digest)


class Database:
    """Wraps one MySQL connection and exposes the queries the app needs."""

    def __init__(self):
        self.conn = None

    # ------------------------------------------------------------------ setup
    def connect(self):
        base = pymysql.connect(**DB_CONFIG)
        with base.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME} CHARACTER SET utf8mb4")
        base.close()
        self.conn = pymysql.connect(**DB_CONFIG, database=DB_NAME,
                                    cursorclass=pymysql.cursors.DictCursor, autocommit=True)
        self._create_tables()
        self._seed()

    def _cursor(self):
        self.conn.ping(reconnect=True)
        return self.conn.cursor()

    def query(self, sql, args=None, one=False):
        with self._cursor() as cur:
            cur.execute(sql, args or ())
            return cur.fetchone() if one else list(cur.fetchall())

    def execute(self, sql, args=None):
        with self._cursor() as cur:
            cur.execute(sql, args or ())
            return cur.lastrowid

    def _create_tables(self):
        statements = [
            """CREATE TABLE IF NOT EXISTS users (
                user_id INT AUTO_INCREMENT PRIMARY KEY,
                full_name VARCHAR(100) NOT NULL,
                email VARCHAR(120) NOT NULL UNIQUE,
                phone VARCHAR(15) NOT NULL,
                password_hash VARCHAR(200) NOT NULL,
                role ENUM('Admin','Driver','Customer') NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP)""",
            """CREATE TABLE IF NOT EXISTS drivers (
                driver_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL UNIQUE,
                license_number VARCHAR(30) NOT NULL UNIQUE,
                availability TINYINT(1) NOT NULL DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE)""",
            """CREATE TABLE IF NOT EXISTS taxis (
                taxi_id INT AUTO_INCREMENT PRIMARY KEY,
                driver_id INT NOT NULL,
                vehicle_number VARCHAR(20) NOT NULL UNIQUE,
                model VARCHAR(50) NOT NULL,
                taxi_type ENUM('Economy','Standard','Premium') NOT NULL,
                FOREIGN KEY (driver_id) REFERENCES drivers(driver_id) ON DELETE CASCADE)""",
            """CREATE TABLE IF NOT EXISTS bookings (
                booking_id INT AUTO_INCREMENT PRIMARY KEY,
                customer_id INT NOT NULL,
                taxi_id INT NOT NULL,
                driver_id INT NOT NULL,
                pickup_location VARCHAR(120) NOT NULL,
                drop_location VARCHAR(120) NOT NULL,
                booking_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                fare DECIMAL(10,2) NOT NULL,
                booking_status ENUM('Pending','Confirmed','Rejected','Cancelled','Completed')
                    NOT NULL DEFAULT 'Pending',
                FOREIGN KEY (customer_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY (taxi_id) REFERENCES taxis(taxi_id) ON DELETE CASCADE,
                FOREIGN KEY (driver_id) REFERENCES drivers(driver_id) ON DELETE CASCADE)""",
            """CREATE TABLE IF NOT EXISTS payments (
                payment_id INT AUTO_INCREMENT PRIMARY KEY,
                booking_id INT NOT NULL UNIQUE,
                amount DECIMAL(10,2) NOT NULL,
                payment_method VARCHAR(30) NOT NULL,
                payment_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                payment_status ENUM('Paid','Pending','Failed') NOT NULL DEFAULT 'Paid',
                FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE)""",
            """CREATE TABLE IF NOT EXISTS ratings (
                rating_id INT AUTO_INCREMENT PRIMARY KEY,
                booking_id INT NOT NULL UNIQUE,
                rating_value TINYINT NOT NULL,
                comment VARCHAR(255),
                rating_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE)""",
            """CREATE TABLE IF NOT EXISTS reports (
                report_id INT AUTO_INCREMENT PRIMARY KEY,
                admin_id INT NOT NULL,
                report_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                report_type VARCHAR(40) NOT NULL,
                report_details TEXT,
                FOREIGN KEY (admin_id) REFERENCES users(user_id) ON DELETE CASCADE)""",
        ]
        for sql in statements:
            self.execute(sql)

    def _seed(self):
        """Create the default admin and three demo drivers on first run."""
        if not self.query("SELECT user_id FROM users WHERE role='Admin'", one=True):
            self._create_account("System Admin", ADMIN_EMAIL, "9800000000", ADMIN_PASSWORD, "Admin")
        if not self.query("SELECT driver_id FROM drivers LIMIT 1", one=True):
            demo = [
                ("Ram Bahadur Thapa", "ram.driver@taxi.com", "9841000001", "LIC-10001",
                 "BA 1 KHA 1234", "Suzuki Alto", "Economy"),
                ("Sita Gurung", "sita.driver@taxi.com", "9841000002", "LIC-10002",
                 "BA 2 CHA 5678", "Hyundai i10", "Standard"),
                ("Hari Prasad Karki", "hari.driver@taxi.com", "9841000003", "LIC-10003",
                 "BA 3 PA 9012", "Toyota Camry", "Premium"),
            ]
            for name, email, phone, lic, veh, model, ttype in demo:
                self._create_account(name, email, phone, "Driver@123", "Driver", lic, veh, model, ttype)

    # --------------------------------------------------------- accounts / auth
    def _create_account(self, full_name, email, phone, password, role,
                        license_number=None, vehicle_number=None, model=None, taxi_type=None):
        user_id = self.execute(
            "INSERT INTO users (full_name, email, phone, password_hash, role) VALUES (%s,%s,%s,%s,%s)",
            (full_name, email.lower(), phone, hash_password(password), role))
        if role == "Driver":
            driver_id = self.execute(
                "INSERT INTO drivers (user_id, license_number) VALUES (%s,%s)", (user_id, license_number))
            self.execute(
                "INSERT INTO taxis (driver_id, vehicle_number, model, taxi_type) VALUES (%s,%s,%s,%s)",
                (driver_id, vehicle_number.upper(), model, taxi_type))
        return user_id

    def register_user(self, full_name, email, phone, password, role,
                      license_number=None, vehicle_number=None, model=None, taxi_type=None):
        """Public registration - only Customer and Driver roles are allowed."""
        if role not in ("Customer", "Driver"):
            return False, "Only Customer and Driver accounts can be registered."
        if self.query("SELECT user_id FROM users WHERE email=%s", (email.lower(),), one=True):
            return False, "This email is already registered."
        if role == "Driver":
            if self.query("SELECT 1 FROM drivers WHERE license_number=%s", (license_number,), one=True):
                return False, "This license number is already registered."
            if self.query("SELECT 1 FROM taxis WHERE vehicle_number=%s", (vehicle_number.upper(),), one=True):
                return False, "This vehicle number is already registered."
        self._create_account(full_name, email, phone, password, role,
                             license_number, vehicle_number, model, taxi_type)
        return True, "Account created successfully."

    def login(self, email, password, role):
        user = self.query("SELECT * FROM users WHERE email=%s AND role=%s", (email.lower(), role), one=True)
        if not user or not verify_password(password, user["password_hash"]):
            return None
        user.pop("password_hash")
        if role == "Driver":
            drv = self.query("SELECT driver_id FROM drivers WHERE user_id=%s", (user["user_id"],), one=True)
            user["driver_id"] = drv["driver_id"] if drv else None
        return user

    # ----------------------------------------------------------------- taxis
    def list_available_taxis(self):
        return self.query("""
            SELECT t.taxi_id, t.vehicle_number, t.model, t.taxi_type, d.driver_id,
                   u.full_name AS driver_name, u.phone,
                   (SELECT COALESCE(ROUND(AVG(r.rating_value),1),0) FROM ratings r
                      JOIN bookings b ON b.booking_id = r.booking_id
                     WHERE b.driver_id = d.driver_id) AS rating
            FROM taxis t
            JOIN drivers d ON d.driver_id = t.driver_id
            JOIN users u ON u.user_id = d.user_id
            WHERE d.availability = 1
            ORDER BY t.taxi_type, u.full_name""")

    def get_driver_profile(self, driver_id):
        return self.query("""
            SELECT u.full_name, u.email, u.phone, d.driver_id, d.license_number, d.availability,
                   t.vehicle_number, t.model, t.taxi_type
            FROM drivers d JOIN users u ON u.user_id = d.user_id
            LEFT JOIN taxis t ON t.driver_id = d.driver_id
            WHERE d.driver_id=%s""", (driver_id,), one=True)

    def set_availability(self, driver_id, available):
        self.execute("UPDATE drivers SET availability=%s WHERE driver_id=%s", (1 if available else 0, driver_id))

    # -------------------------------------------------------------- bookings
    def create_booking(self, customer_id, taxi_id, driver_id, pickup, drop, fare):
        return self.execute(
            """INSERT INTO bookings (customer_id, taxi_id, driver_id, pickup_location, drop_location, fare)
               VALUES (%s,%s,%s,%s,%s,%s)""", (customer_id, taxi_id, driver_id, pickup, drop, fare))

    def customer_bookings(self, customer_id):
        return self.query("""
            SELECT b.booking_id, b.pickup_location, b.drop_location, b.booking_date, b.fare,
                   b.booking_status, b.driver_id, u.full_name AS driver_name, t.vehicle_number,
                   (SELECT COUNT(*) FROM ratings r WHERE r.booking_id = b.booking_id) AS rated
            FROM bookings b
            JOIN drivers d ON d.driver_id = b.driver_id
            JOIN users u ON u.user_id = d.user_id
            JOIN taxis t ON t.taxi_id = b.taxi_id
            WHERE b.customer_id=%s ORDER BY b.booking_id DESC""", (customer_id,))

    def driver_bookings(self, driver_id):
        return self.query("""
            SELECT b.booking_id, u.full_name AS customer_name, u.phone, b.pickup_location,
                   b.drop_location, b.booking_date, b.fare, b.booking_status
            FROM bookings b JOIN users u ON u.user_id = b.customer_id
            WHERE b.driver_id=%s ORDER BY b.booking_id DESC""", (driver_id,))

    def all_bookings(self, status=None):
        sql = """
            SELECT b.booking_id, c.full_name AS customer_name, u.full_name AS driver_name,
                   b.pickup_location, b.drop_location, b.booking_date, b.fare, b.booking_status
            FROM bookings b
            JOIN users c ON c.user_id = b.customer_id
            JOIN drivers d ON d.driver_id = b.driver_id
            JOIN users u ON u.user_id = d.user_id"""
        args = ()
        if status and status != "All":
            sql += " WHERE b.booking_status=%s"
            args = (status,)
        return self.query(sql + " ORDER BY b.booking_id DESC", args)

    def update_booking_status(self, booking_id, status):
        self.execute("UPDATE bookings SET booking_status=%s WHERE booking_id=%s", (status, booking_id))

    # -------------------------------------------------- payments and ratings
    def make_payment(self, booking_id, amount, method):
        """Record the payment and mark the booking as Completed (one transaction)."""
        self.conn.ping(reconnect=True)
        self.conn.begin()
        try:
            self.execute(
                "INSERT INTO payments (booking_id, amount, payment_method, payment_status) VALUES (%s,%s,%s,'Paid')",
                (booking_id, amount, method))
            self.execute("UPDATE bookings SET booking_status='Completed' WHERE booking_id=%s", (booking_id,))
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def add_rating(self, booking_id, value, comment):
        self.execute("INSERT INTO ratings (booking_id, rating_value, comment) VALUES (%s,%s,%s)",
                     (booking_id, value, comment))

    # ------------------------------------------------------------ dashboards
    def customer_stats(self, customer_id):
        row = self.query("""
            SELECT COUNT(*) AS total,
                   COALESCE(SUM(booking_status IN ('Pending','Confirmed')),0) AS active,
                   COALESCE(SUM(booking_status='Completed'),0) AS completed,
                   COALESCE(SUM(CASE WHEN booking_status='Completed' THEN fare END),0) AS spent
            FROM bookings WHERE customer_id=%s""", (customer_id,), one=True)
        return {k: float(v) for k, v in row.items()}

    def driver_stats(self, driver_id):
        row = self.query("""
            SELECT COALESCE(SUM(booking_status='Pending'),0) AS pending,
                   COALESCE(SUM(booking_status='Confirmed'),0) AS confirmed,
                   COALESCE(SUM(booking_status='Completed'),0) AS completed,
                   COALESCE(SUM(CASE WHEN booking_status='Completed' THEN fare END),0) AS earnings
            FROM bookings WHERE driver_id=%s""", (driver_id,), one=True)
        rate = self.query("""
            SELECT COALESCE(ROUND(AVG(r.rating_value),1),0) AS rating FROM ratings r
            JOIN bookings b ON b.booking_id = r.booking_id WHERE b.driver_id=%s""", (driver_id,), one=True)
        stats = {k: float(v) for k, v in row.items()}
        stats["rating"] = float(rate["rating"])
        return stats

    def admin_stats(self):
        q = lambda sql: float(self.query(sql, one=True)["n"])
        return {
            "customers": q("SELECT COUNT(*) AS n FROM users WHERE role='Customer'"),
            "drivers": q("SELECT COUNT(*) AS n FROM drivers"),
            "bookings": q("SELECT COUNT(*) AS n FROM bookings"),
            "revenue": q("SELECT COALESCE(SUM(amount),0) AS n FROM payments WHERE payment_status='Paid'"),
        }

    # ----------------------------------------------------------- admin tools
    def list_customers(self):
        return self.query("""SELECT user_id, full_name, email, phone, created_at FROM users
                             WHERE role='Customer' ORDER BY user_id DESC""")

    def delete_user(self, user_id):
        self.execute("DELETE FROM users WHERE user_id=%s AND role<>'Admin'", (user_id,))

    def list_drivers(self):
        return self.query("""
            SELECT d.driver_id, u.full_name, u.email, u.phone, d.license_number, t.vehicle_number,
                   t.model, t.taxi_type, d.availability,
                   (SELECT COUNT(*) FROM bookings b WHERE b.driver_id = d.driver_id
                      AND b.booking_status='Completed') AS trips,
                   (SELECT COALESCE(SUM(b.fare),0) FROM bookings b WHERE b.driver_id = d.driver_id
                      AND b.booking_status='Completed') AS earnings,
                   (SELECT COALESCE(ROUND(AVG(r.rating_value),1),0) FROM ratings r
                      JOIN bookings b ON b.booking_id = r.booking_id
                     WHERE b.driver_id = d.driver_id) AS rating
            FROM drivers d JOIN users u ON u.user_id = d.user_id
            LEFT JOIN taxis t ON t.driver_id = d.driver_id ORDER BY d.driver_id""")

    def booking_status_counts(self):
        return self.query("""SELECT booking_status, COUNT(*) AS total, COALESCE(SUM(fare),0) AS value
                             FROM bookings GROUP BY booking_status ORDER BY booking_status""")

    def revenue_by_method(self):
        return self.query("""SELECT payment_method, COUNT(*) AS payments, SUM(amount) AS total
                             FROM payments WHERE payment_status='Paid'
                             GROUP BY payment_method ORDER BY total DESC""")

    def save_report(self, admin_id, report_type, details):
        return self.execute("INSERT INTO reports (admin_id, report_type, report_details) VALUES (%s,%s,%s)",
                            (admin_id, report_type, details))
