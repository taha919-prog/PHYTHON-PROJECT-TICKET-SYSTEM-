"""Unit tests for booking rules and permissions.

Run with:  python -m unittest -v
"""

import os
import tempfile
import unittest

from booking_service import BookingService
from models import ADMIN, AuthError, BookingError, User
from storage import JsonStorage, StorageError


class BookingServiceTests(unittest.TestCase):
    """Tests the booking rules against a temporary data folder."""

    def setUp(self):
        """Create an empty temporary data folder, users and one event."""
        self.folder = tempfile.TemporaryDirectory()
        self.storage = JsonStorage(self.folder.name)
        self.service = BookingService(self.storage)
        self.admin = User.create("admin", "admin123", ADMIN)
        self.ann = User.create("ann", "secret1")
        self.bob = User.create("bob", "secret2")
        self.event = self.service.add_event(
            self.admin, "Test Show", "2026-12-25 19:00", 10.0, 5)

    def tearDown(self):
        """Remove the temporary folder."""
        self.folder.cleanup()

    def seats_left(self):
        """Return the seats left for the test event."""
        return self.service.find_event(self.event.event_id).seats_left()

    def test_booking_reduces_seats_and_sets_price(self):
        """A booking takes seats and calculates the total price."""
        booking = self.service.book_ticket(self.ann, self.event.event_id, 2)
        self.assertEqual(booking.total_price, 20.0)
        self.assertEqual(booking.customer_name, "ann")
        self.assertEqual(self.seats_left(), 3)

    def test_overbooking_is_refused(self):
        """Booking more seats than are left raises BookingError."""
        with self.assertRaises(BookingError):
            self.service.book_ticket(self.ann, self.event.event_id, 6)

    def test_cancel_returns_seats(self):
        """Cancelling a booking gives its seats back."""
        booking = self.service.book_ticket(self.ann, self.event.event_id, 3)
        self.service.cancel_booking(self.ann, booking.booking_id)
        self.assertEqual(self.seats_left(), 5)

    def test_double_cancel_is_refused(self):
        """A booking cannot be cancelled twice."""
        booking = self.service.book_ticket(self.ann, self.event.event_id, 1)
        self.service.cancel_booking(self.ann, booking.booking_id)
        with self.assertRaises(BookingError):
            self.service.cancel_booking(self.ann, booking.booking_id)

    def test_invalid_event_data_is_refused(self):
        """Bad dates and negative prices are rejected."""
        with self.assertRaises(BookingError):
            self.service.add_event(self.admin, "X", "25/12/2026", 10.0, 5)
        with self.assertRaises(BookingError):
            self.service.add_event(
                self.admin, "X", "2026-12-25 19:00", -1.0, 5)

    def test_report_counts_only_active_bookings(self):
        """Cancelled bookings do not count towards revenue."""
        keep = self.service.book_ticket(self.ann, self.event.event_id, 2)
        drop = self.service.book_ticket(self.bob, self.event.event_id, 1)
        self.service.cancel_booking(self.bob, drop.booking_id)
        row = self.service.sales_summary()[0]
        self.assertEqual(row["sold"], keep.quantity)
        self.assertEqual(row["revenue"], 20.0)

    def test_corrupted_file_raises_storage_error(self):
        """A damaged JSON file is reported, not silently overwritten."""
        with open(self.storage.events_file, "w", encoding="utf-8") as f:
            f.write("{not valid json")
        with self.assertRaises(StorageError):
            self.service.get_events()
        self.assertTrue(os.path.exists(self.storage.events_file))

    def test_normal_user_cannot_use_admin_functions(self):
        """Adding events, reports and all bookings are admin only."""
        with self.assertRaises(AuthError):
            self.service.add_event(
                self.ann, "X", "2026-12-25 19:00", 5.0, 10)
        with self.assertRaises(AuthError):
            self.service.build_report(self.ann)
        with self.assertRaises(AuthError):
            self.service.get_all_bookings(self.ann)

    def test_admin_can_use_admin_functions(self):
        """Admins can read the report and all bookings."""
        self.service.book_ticket(self.ann, self.event.event_id, 1)
        self.assertIn("Total revenue", self.service.build_report(self.admin))
        self.assertEqual(len(self.service.get_all_bookings(self.admin)), 1)

    def test_user_cannot_cancel_someone_elses_booking(self):
        """Only the owner (or an admin) may cancel a booking."""
        booking = self.service.book_ticket(self.ann, self.event.event_id, 1)
        with self.assertRaises(AuthError):
            self.service.cancel_booking(self.bob, booking.booking_id)
        self.service.cancel_booking(self.admin, booking.booking_id)
        self.assertEqual(self.seats_left(), 5)

    def test_my_bookings_shows_only_own_bookings(self):
        """A normal user only sees their own bookings."""
        self.service.book_ticket(self.ann, self.event.event_id, 1)
        self.service.book_ticket(self.bob, self.event.event_id, 2)
        mine = self.service.get_my_bookings(self.ann)
        self.assertEqual([b.customer_name for b in mine], ["ann"])


if __name__ == "__main__":
    unittest.main()
