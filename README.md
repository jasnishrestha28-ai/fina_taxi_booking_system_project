# Taxi Booking System  -  "Tap. Ride. Arrive."
Python + Tkinter + pymysql (OOP).  L4 Software Engineering final project.

## Setup
1. Install Python 3.10+ (Tkinter is included on Windows/macOS) and start MySQL.
2. `pip install -r requirements.txt`
3. Open `database.py` and check DB_CONFIG (default: localhost, user root, empty password, port 3007)
   or set env vars TAXI_DB_HOST / TAXI_DB_PORT / TAXI_DB_USER / TAXI_DB_PASSWORD.
4. `python main.py`  - the database, tables and demo data are created automatically.

## Demo accounts
| Role     | Email               | Password   |
|----------|---------------------|------------|
| Admin    | admin@taxi.com      | Admin@123  |
| Driver   | ram.driver@taxi.com | Driver@123 |
| Customer | register your own on the Register screen |

## Files
| File | Purpose |
|------|---------|
| main.py | App window, switches between screens |
| database.py | `Database` class - schema, seed data, every SQL query |
| utils.py | Locations, fare estimate, validation, `db_guard` error handler |
| theme.py | Colours, fonts, styled widgets, taxi artwork |
| base_ui.py | Shared dashboard layout (header, sidebar) |
| auth_ui.py | Login + Registration (Customer/Driver only) |
| customer_ui.py | Search, select, book, cancel, pay, rate |
| driver_ui.py | Availability, view bookings, accept / reject |
| admin_ui.py | Manage customers/bookings, driver details, reports |

## Tables
users, drivers, taxis, bookings, payments, ratings, reports
