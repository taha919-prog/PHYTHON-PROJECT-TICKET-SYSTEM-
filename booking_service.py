"""Business rules of the Ticket Booking System.

BookingService contains every rule (seat checks, ownership, permissions,
reports) but never prints or asks for input; that is main.py's job.
Permissions are checked here, so they cannot be bypassed by the menu.
"""

from datetime import datetime

from models import AuthError, Booking, BookingError, Event


class BookingService:
    """Coordinates events and bookings on top of a storage object."""

    def __init__(self, storage):
        """Use the given storage object (e.g. JsonStorage)."""
        self.storage = storage

    @staticmethod
    def _next_id(items, attribute):
        """Return the next free integer ID for a list of objects."""
        return max((getattr(i, attribute) for i in items), default=0) + 1

    @staticmethod
    def _require_admin(user):
        """Raise AuthError unless the user is an admin."""
        if not user.is_admin():
            raise AuthError("This action needs an admin account.")

    def get_events(self):
        """Return the list of all events (allowed for every user)."""
        return self.storage.load_events()

    def find_event(self, event_id):
        """Return one event by ID, or None if it does not exist."""
        for event in self.storage.load_events():
            if event.event_id == event_id:
                return event
        return None

    def add_event(self, user, name, date, price, total_seats):
        """Admin only: create a new event, save it and return it."""
        self._require_admin(user)
        events = self.storage.load_events()
        event = Event(self._next_id(events, "event_id"), name.strip(),
                      date.strip(), price, total_seats)
        events.append(event)
        self.storage.save_events(events)
        return event

    def book_ticket(self, user, event_id, quantity):
        """Book tickets for the logged-in user and return the Booking.

        Raises BookingError if the event does not exist, the quantity is
        invalid or too few seats are left.
        """
        events = self.storage.load_events()
        event = next((e for e in events if e.event_id == event_id), None)
        if event is None:
            raise BookingError("Event not found.")
        event.reserve(quantity)

        bookings = self.storage.load_bookings()
        booking = Booking(self._next_id(bookings, "booking_id"), event_id,
                          user.username, quantity,
                          round(quantity * event.price, 2))
        bookings.append(booking)
        self.storage.save_events(events)
        self.storage.save_bookings(bookings)
        return booking

    def cancel_booking(self, user, booking_id):
        """Cancel a booking and return the seats to its event.

        Normal users may only cancel their own bookings; admins may
        cancel any booking.
        """
        bookings = self.storage.load_bookings()
        booking = next(
            (b for b in bookings if b.booking_id == booking_id), None)
        if booking is None:
            raise BookingError("Booking not found.")
        if not user.is_admin() and booking.customer_name != user.username:
            raise AuthError("You can only cancel your own bookings.")
        booking.cancel()

        events = self.storage.load_events()
        for event in events:
            if event.event_id == booking.event_id:
                event.release(booking.quantity)
        self.storage.save_events(events)
        self.storage.save_bookings(bookings)
        return booking

    def get_my_bookings(self, user):
        """Return the bookings that belong to the logged-in user."""
        return [b for b in self.storage.load_bookings()
                if b.customer_name == user.username]

    def get_all_bookings(self, user):
        """Admin only: return every booking of every customer."""
        self._require_admin(user)
        return self.storage.load_bookings()

    def sales_summary(self):
        """Return one dict per event with tickets sold and revenue."""
        bookings = self.storage.load_bookings()
        summary = []
        for event in self.storage.load_events():
            sold = 0
            revenue = 0.0
            for booking in bookings:
                if booking.event_id == event.event_id and booking.is_active():
                    sold += booking.quantity
                    revenue += booking.total_price
            summary.append({"event": event, "sold": sold,
                            "revenue": revenue})
        return summary

    def build_report(self, user):
        """Admin only: return a text sales report for all events."""
        self._require_admin(user)
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        lines = [f"TICKET SALES REPORT - {stamp}", "=" * 56,
                 f"{'ID':<4}{'Event':<24}{'Sold':>6}{'Left':>8}"
                 f"{'Revenue':>14}", "-" * 56]
        total = 0.0
        for row in self.sales_summary():
            event = row["event"]
            total += row["revenue"]
            lines.append(f"{event.event_id:<4}{event.name[:23]:<24}"
                         f"{row['sold']:>6}{event.seats_left():>8}"
                         f"{row['revenue']:>14.2f}")
        cancelled = sum(1 for b in self.storage.load_bookings()
                        if not b.is_active())
        lines += ["-" * 56, f"Total revenue: {total:.2f}",
                  f"Cancelled bookings: {cancelled}"]
        return "\n".join(lines) + "\n"
