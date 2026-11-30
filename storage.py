"""File storage for the Ticket Booking System.

JsonStorage is the only class that touches the disk. Corrupted files
raise StorageError instead of being silently replaced by empty data.
"""

import json
import os
import tempfile

from models import Booking, Event, User

DEFAULT_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "data")


class StorageError(Exception):
    """Raised when a data file cannot be read or written."""


class JsonStorage:
    """Reads and writes events, bookings and users as JSON files."""

    def __init__(self, data_dir=DEFAULT_DIR):
        """Remember where the data files live."""
        self.data_dir = data_dir
        self.events_file = os.path.join(data_dir, "events.json")
        self.bookings_file = os.path.join(data_dir, "bookings.json")
        self.users_file = os.path.join(data_dir, "users.json")

    def _read(self, path):
        """Return the list stored in a JSON file ([] if missing/empty)."""
        if not os.path.exists(path):
            return []
        name = os.path.basename(path)
        try:
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
            if not text.strip():
                return []
            data = json.loads(text)
        except json.JSONDecodeError as error:
            raise StorageError(f"{name} is corrupted: {error}") from error
        except OSError as error:
            raise StorageError(f"Cannot read {name}: {error}") from error
        if not isinstance(data, list):
            raise StorageError(f"{name} must contain a list.")
        return data

    def _write(self, path, items):
        """Write a list of dictionaries to a JSON file safely."""
        try:
            os.makedirs(self.data_dir, exist_ok=True)
            handle_id, temp_path = tempfile.mkstemp(
                dir=self.data_dir, suffix=".tmp")
            with os.fdopen(handle_id, "w", encoding="utf-8") as handle:
                json.dump(items, handle, indent=2)
            os.replace(temp_path, path)
        except OSError as error:
            name = os.path.basename(path)
            raise StorageError(f"Cannot write {name}: {error}") from error

    def _load(self, path, model):
        """Load a JSON file and convert every entry to a model object."""
        try:
            return [model.from_dict(item) for item in self._read(path)]
        except (TypeError, ValueError, KeyError, AttributeError) as error:
            name = os.path.basename(path)
            raise StorageError(
                f"{name} has an invalid entry: {error}") from error

    def load_events(self):
        """Return all events as Event objects."""
        return self._load(self.events_file, Event)

    def save_events(self, events):
        """Save a list of Event objects."""
        self._write(self.events_file, [e.to_dict() for e in events])

    def load_bookings(self):
        """Return all bookings as Booking objects."""
        return self._load(self.bookings_file, Booking)

    def save_bookings(self, bookings):
        """Save a list of Booking objects."""
        self._write(self.bookings_file, [b.to_dict() for b in bookings])

    def load_users(self):
        """Return all user accounts as User objects."""
        return self._load(self.users_file, User)

    def save_users(self, users):
        """Save a list of User objects."""
        self._write(self.users_file, [u.to_dict() for u in users])

    def write_text(self, filename, text):
        """Write a text file (e.g. a report) and return its path."""
        path = os.path.join(self.data_dir, filename)
        try:
            os.makedirs(self.data_dir, exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
        except OSError as error:
            raise StorageError(f"Cannot write {filename}: {error}") from error
        return path
