"""utils.py - helper functions shared by every screen.

Contains: location data, fare estimation, input validation and a decorator
that turns database errors into friendly pop-ups instead of crashes.
"""
import functools
import math
import re
from tkinter import messagebox

import pymysql

# ---------------------------------------------------------------------------
# Locations (Kathmandu Valley) - used for pickup/drop and distance estimation
# ---------------------------------------------------------------------------
LOCATIONS = {
    "Thamel": (27.7154, 85.3123),
    "Lazimpat": (27.7243, 85.3232),
    "Balaju": (27.7358, 85.3014),
    "Swayambhunath": (27.7149, 85.2906),
    "Kalanki": (27.6935, 85.2813),
    "Kirtipur": (27.6789, 85.2779),
    "Maitighar": (27.6942, 85.3207),
    "Kupondole": (27.6860, 85.3175),
    "Pulchowk": (27.6772, 85.3157),
    "Kumaripati (PCPS)": (27.6700, 85.3178),
    "Lagankhel": (27.6667, 85.3225),
    "Satdobato": (27.6578, 85.3256),
    "Patan Durbar Square": (27.6728, 85.3250),
    "New Baneshwor": (27.6893, 85.3419),
    "Koteshwor": (27.6786, 85.3492),
    "Chabahil": (27.7176, 85.3459),
    "Boudhanath": (27.7215, 85.3620),
    "Tribhuvan Airport": (27.6966, 85.3591),
    "Bhaktapur": (27.6710, 85.4298),
}

# taxi type -> (base fare, rate per km) in Nepali Rupees
RATES = {"Economy": (100, 40), "Standard": (130, 55), "Premium": (200, 80)}
TAXI_TYPES = list(RATES)
DEFAULT_KM = 5.0


def distance_km(pickup, drop):
    """Road distance estimate (haversine x 1.3). Returns (km, is_exact)."""
    if pickup in LOCATIONS and drop in LOCATIONS:
        (lat1, lon1), (lat2, lon2) = LOCATIONS[pickup], LOCATIONS[drop]
        p1, p2 = math.radians(lat1), math.radians(lat2)
        d_phi, d_lam = p2 - p1, math.radians(lon2 - lon1)
        h = math.sin(d_phi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(d_lam / 2) ** 2
        km = 2 * 6371 * math.asin(math.sqrt(h)) * 1.3
        return max(round(km, 1), 1.0), True
    return DEFAULT_KM, False


def estimate_fare(taxi_type, pickup, drop):
    """Return (fare, km, is_exact) for the chosen taxi type."""
    base, per_km = RATES.get(taxi_type, RATES["Standard"])
    km, exact = distance_km(pickup, drop)
    return round(base + per_km * km, 2), km, exact


def rs(amount):
    """Format a number as Nepali rupees."""
    return f"Rs. {float(amount or 0):,.2f}"


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
PHONE_RE = re.compile(r"^9\d{9}$")
LICENSE_RE = re.compile(r"^[A-Za-z0-9-]{5,20}$")
VEHICLE_RE = re.compile(r"^[A-Za-z0-9 -]{4,15}$")


def validate_registration(data, role):
    """Return an error message for the first invalid field, or None if OK."""
    if len(data["full_name"]) < 3:
        return "Full name must be at least 3 characters."
    if not EMAIL_RE.match(data["email"]):
        return "Please enter a valid email address."
    if not PHONE_RE.match(data["phone"]):
        return "Phone must be a 10-digit mobile number starting with 9."
    pw = data["password"]
    if len(pw) < 8 or not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        return "Password must be 8+ characters and contain letters and numbers."
    if pw != data["confirm"]:
        return "Passwords do not match."
    if role == "Driver":
        if not LICENSE_RE.match(data["license_number"]):
            return "License number must be 5-20 letters, digits or hyphens."
        if not VEHICLE_RE.match(data["vehicle_number"]):
            return "Please enter a valid vehicle number."
        if len(data["model"]) < 2:
            return "Please enter the vehicle model."
        if data["taxi_type"] not in TAXI_TYPES:
            return "Please choose a taxi type."
    return None


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------
def db_guard(func):
    """Show a friendly message if a database call fails (no crash)."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except pymysql.MySQLError as err:
            messagebox.showerror("Database Error",
                                 f"Something went wrong with the database.\n\n{err}")
    return wrapper
