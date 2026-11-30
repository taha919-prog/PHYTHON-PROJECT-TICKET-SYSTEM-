"""Data models for the Ticket Booking System.

Defines the Event, Booking and User classes plus the exceptions that
are raised when data, a booking rule or a permission check fails.
"""

import hashlib
import hmac
import secrets
from dataclasses import asdict, dataclass
from datetime import datetime

DATE_FORMAT = "%Y-%m-%d %H:%M"
CONFIRMED = "CONFIRMED"
CANCELLED = "CANCELLED"

ADMIN = "admin"
USER = "user"
ROLES = (ADMIN, USER)
MIN_PASSWORD_LENGTH = 6
PBKDF2_ROUNDS = 100_000


class BookingError(ValueError):
    """Raised when data or a booking rule is invalid."""


class AuthError(Exception):
    """Raised when a login fails or a user lacks permission."""


@dataclass
class Event:
    """An event people can book tickets for (movie, concert, match)."""

    event_id: int
    name: str
    date: str
    price: float
    total_seats: int
    booked_seats: int = 0

    def __post_init__(self):
        """Validate the values given when the event is created."""
        if not self.name.strip():
            raise BookingError("Event name cannot be empty.")
        try:
            datetime.strptime(self.date, DATE_FORMAT)
        except ValueError:
            raise BookingError(
                "Date must look like 2026-12-25 19:00.") from None
        if self.price < 0:
            raise BookingError("Price cannot be negative.")
        if self.total_seats < 1:
            raise BookingError("An event needs at least one seat.")
        if not 0 <= self.booked_seats <= self.total_seats:
            raise BookingError("Booked seats are out of range.")

    def seats_left(self):
        """Return how many seats are still available."""
        return self.total_seats - self.booked_seats

    def is_sold_out(self):
        """Return True when no seats are left."""
        return self.seats_left() == 0

    def reserve(self, quantity):
        """Take seats for a booking; raise BookingError if impossible."""
        if quantity < 1:
            raise BookingError("Quantity must be at least 1.")
        if quantity > self.seats_left():
            raise BookingError(f"Only {self.seats_left()} seat(s) left.")
        self.booked_seats += quantity

    def release(self, quantity):
        """Give seats back after a cancellation."""
        self.booked_seats = max(0, self.booked_seats - quantity)

    def to_dict(self):
        """Convert the event to a dictionary so it can be saved as JSON."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        """Build an Event from a dictionary loaded from JSON."""
        return cls(**data)

    def __str__(self):
        """Return one formatted table row for the event."""
        return (f"{self.event_id:<4}{self.name[:23]:<24}{self.date:<18}"
                f"{self.price:>8.2f}{self.seats_left():>11}")


@dataclass
class Booking:
    """A booking made by a customer for one event."""

    booking_id: int
    event_id: int
    customer_name: str
    quantity: int
    total_price: float
    status: str = CONFIRMED

    def __post_init__(self):
        """Validate the values given when the booking is created."""
        if not self.customer_name.strip():
            raise BookingError("Customer name cannot be empty.")
        if self.quantity < 1:
            raise BookingError("Quantity must be at least 1.")
        if self.status not in (CONFIRMED, CANCELLED):
            raise BookingError(f"Unknown status: {self.status}")

    def is_active(self):
        """Return True while the booking has not been cancelled."""
        return self.status == CONFIRMED

    def cancel(self):
        """Mark the booking as cancelled; raise if it already is."""
        if not self.is_active():
            raise BookingError("Booking is already cancelled.")
        self.status = CANCELLED

    def to_dict(self):
        """Convert the booking to a dictionary so it can be saved."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        """Build a Booking from a dictionary loaded from JSON."""
        return cls(**data)

    def __str__(self):
        """Return a one-line description of the booking."""
        return (f"#{self.booking_id} | event {self.event_id} | "
                f"{self.quantity} ticket(s) | {self.total_price:.2f} | "
                f"{self.status}")


@dataclass
class User:
    """A person who can log in, either an admin or a normal user."""

    username: str
    password_hash: str
    salt: str
    role: str = USER

    def __post_init__(self):
        """Validate the username and role."""
        plain = self.username.replace("_", "").replace(".", "")
        if len(self.username) < 3 or not plain.isalnum():
            raise BookingError(
                "Username needs 3+ letters, digits, '_' or '.'.")
        if self.role not in ROLES:
            raise BookingError(f"Unknown role: {self.role}")

    @staticmethod
    def hash_password(password, salt):
        """Return the salted PBKDF2 hash of a password as hex text."""
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt),
            PBKDF2_ROUNDS)
        return digest.hex()

    @staticmethod
    def check_password_rules(password):
        """Raise BookingError if the password is too short."""
        if len(password) < MIN_PASSWORD_LENGTH:
            raise BookingError(
                f"Password needs at least {MIN_PASSWORD_LENGTH} "
                "characters.")

    @classmethod
    def create(cls, username, password, role=USER):
        """Create a user with a freshly salted password hash."""
        cls.check_password_rules(password)
        salt = secrets.token_hex(16)
        return cls(username.strip().lower(),
                   cls.hash_password(password, salt), salt, role)

    def check_password(self, password):
        """Return True if the password matches the stored hash."""
        attempt = self.hash_password(password, self.salt)
        return hmac.compare_digest(attempt, self.password_hash)

    def set_password(self, new_password):
        """Replace the password using a new random salt."""
        self.check_password_rules(new_password)
        self.salt = secrets.token_hex(16)
        self.password_hash = self.hash_password(new_password, self.salt)

    def is_admin(self):
        """Return True if the user has the admin role."""
        return self.role == ADMIN

    def to_dict(self):
        """Convert the user to a dictionary so it can be saved."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        """Build a User from a dictionary loaded from JSON."""
        return cls(**data)

    def __str__(self):
        """Return a one-line description (never shows the password)."""
        return f"{self.username:<20}{self.role}"
