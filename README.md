# Ticket Booking System

A menu-driven Python program for a small ticket office (cinema, concert hall,
sports club). Users log in with a password and get a menu that depends on
their role: **admins** manage events, users and reports, **normal users**
book and cancel their own tickets. All data is stored in JSON files, so no
database or external packages are needed.

Built as a programming-fundamentals project: classes and objects, control
structures, file I/O, exception handling, multiple modules and PEP 8 style.

## Requirements

- Python 3.8 or newer
- No external libraries

## Installation

```bash
git clone https://github.com/<your-username>/ticket-booking-system.git
cd ticket-booking-system
```

(Or download the repository as a ZIP file and unzip it.)

## Running the program

```bash
python main.py        # on some systems: python3 main.py
```

## Running the tests

```bash
python -m unittest -v
```

## Demo accounts (sample data)

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | admin |
| `anna` | `user123` | normal user |
| `omar` | `user123` | normal user |

These are for demonstration only. Change the passwords from the menu
(*Change password*) or delete `data/users.json`: on the next start a new
`admin` account (password `admin123`) is created automatically.

## Roles and permissions

| Action | Visitor | Normal user | Admin |
|---|:---:|:---:|:---:|
| Register a normal account | yes | - | - |
| View events | - | yes | yes |
| Book tickets | - | yes | - |
| View / cancel own bookings | - | yes | - |
| Add events | - | - | yes |
| View all bookings, cancel any booking | - | - | yes |
| Sales report | - | - | yes |
| Add users (including admins), list users | - | - | yes |
| Change own password | - | yes | yes |

Permissions are enforced in `booking_service.py` and `auth.py`, not only in
the menu, so a normal user cannot reach admin functions.

## Example usage

Start screen and login:

```text
=== TICKET BOOKING SYSTEM ===
1. Log in
2. Register as new user
0. Exit
Choose: 1
Username: anna
Password:

Welcome, anna!
```

Normal user menu:

```text
=== TICKET BOOKING SYSTEM [USER: anna] ===
1. View events
2. Book tickets
3. My bookings
4. Cancel my booking
5. Change password
0. Log out
```

Booking two tickets for event 1:

```text
Choose: 2
Event ID to book: 1
Number of tickets: 2

Booked! Booking ID: 3 | Total: 60.00
```

Admin menu:

```text
=== TICKET BOOKING SYSTEM [ADMIN: admin] ===
1. View events
2. Add event
3. View all bookings
4. Cancel any booking
5. Sales report
6. Add user
7. List users
8. Change password
0. Log out
```

Invalid actions are refused with a clear message instead of crashing, for
example a normal user trying to cancel someone else's booking:

```text
Error: You can only cancel your own bookings.
```

## Key features

- Login with salted password hashes (PBKDF2), never plain text
- Two roles (admin, normal user) with different menus and permissions
- Add events with date, price and capacity (input is validated)
- Book tickets with automatic price calculation and seat checks
- Users only see and cancel their own bookings; admins see everything
- Sales report (tickets sold, seats left, revenue, cancellations) printed
  and saved to `data/sales_report.txt`
- Safe file handling: corrupted data files raise an error instead of being
  silently overwritten
- 21 unit tests for the booking rules, permissions and login

## Files

| File | Purpose |
|---|---|
| `main.py` | `ConsoleUI` class: login screen and role-based menus |
| `auth.py` | `AuthService` class: register, login, change password |
| `booking_service.py` | `BookingService` class: booking rules, permissions, report |
| `models.py` | `Event`, `Booking`, `User` classes and the exceptions |
| `storage.py` | `JsonStorage` class: the only code that reads/writes files |
| `test_booking.py` | Tests for booking rules and permissions |
| `test_auth.py` | Tests for accounts, login and passwords |
| `data/events.json` | Sample events (can be edited by hand) |
| `data/bookings.json` | Sample bookings (one confirmed, one cancelled) |
| `data/users.json` | Sample accounts with hashed passwords |

How the parts depend on each other:

```text
main.py -> booking_service.py -> storage.py -> data/*.json
   |                |
   +--> auth.py ----+
            |
       models.py (used by all)
```

## Data format

Each event in `data/events.json`:

```json
{"event_id": 5, "name": "Comedy Night", "date": "2026-12-30 20:00",
 "price": 18.0, "total_seats": 120, "booked_seats": 0}
```

`event_id` must be unique and `date` must use `YYYY-MM-DD HH:MM`.
In `data/bookings.json`, `customer_name` holds the username of the booking
owner. Do not edit `data/users.json` by hand: create accounts from the menu.

## Resetting the data

Set `data/bookings.json` to `[]` and set `booked_seats` to `0` for every
event in `data/events.json`.

## Possible improvements

- Lock an account after repeated failed logins
- Seat numbers instead of quantity only
- SQLite instead of JSON
- Graphical or web interface
