"""Entry point of the Ticket Booking System.

ConsoleUI shows the login screen and a menu that depends on the role of
the logged-in user (admin or normal user). Run with:
    python main.py
"""

from getpass import getpass

from auth import DEFAULT_ADMIN, DEFAULT_PASSWORD, AuthService
from booking_service import BookingService
from models import ADMIN, AuthError, BookingError
from storage import JsonStorage, StorageError

MAX_LOGIN_ATTEMPTS = 3


class ConsoleUI:
    """Menu-driven console interface with role-based menus."""

    def __init__(self, service, auth):
        """Use the given booking and authentication services."""
        self.service = service
        self.auth = auth
        self.current_user = None

    @staticmethod
    def ask_int(prompt):
        """Ask for a whole number and repeat until it is valid."""
        while True:
            try:
                return int(input(prompt))
            except ValueError:
                print("Please enter a whole number.")

    @staticmethod
    def ask_float(prompt):
        """Ask for a decimal number and repeat until it is valid."""
        while True:
            try:
                return float(input(prompt))
            except ValueError:
                print("Please enter a valid number.")

    def show_events(self):
        """Print every event with its price and remaining seats."""
        events = self.service.get_events()
        if not events:
            print("No events yet.")
            return
        print(f"\n{'ID':<4}{'Name':<24}{'Date':<18}"
              f"{'Price':>8}{'Seats left':>11}")
        print("-" * 65)
        for event in events:
            print(event)

    def book_menu(self):
        """Ask for event and quantity, then book for the current user."""
        self.show_events()
        event_id = self.ask_int("\nEvent ID to book: ")
        quantity = self.ask_int("Number of tickets: ")
        booking = self.service.book_ticket(
            self.current_user, event_id, quantity)
        print(f"\nBooked! Booking ID: {booking.booking_id} | "
              f"Total: {booking.total_price:.2f}")

    def cancel_menu(self):
        """Ask for a booking ID and cancel it (rules in the service)."""
        booking_id = self.ask_int("Booking ID to cancel: ")
        booking = self.service.cancel_booking(self.current_user, booking_id)
        print(f"Booking #{booking.booking_id} cancelled.")

    def print_bookings(self, bookings, show_customer):
        """Print a list of bookings with the event name."""
        if not bookings:
            print("No bookings found.")
            return
        for booking in bookings:
            event = self.service.find_event(booking.event_id)
            event_name = event.name if event else "Unknown event"
            who = f"{booking.customer_name} | " if show_customer else ""
            print(f"#{booking.booking_id} | {who}{event_name} | "
                  f"{booking.quantity} ticket(s) | "
                  f"{booking.total_price:.2f} | {booking.status}")

    def my_bookings_menu(self):
        """Show the bookings of the logged-in user."""
        bookings = self.service.get_my_bookings(self.current_user)
        self.print_bookings(bookings, show_customer=False)

    def all_bookings_menu(self):
        """Admin: show the bookings of all customers."""
        bookings = self.service.get_all_bookings(self.current_user)
        self.print_bookings(bookings, show_customer=True)

    def add_event_menu(self):
        """Admin: create a new event."""
        name = input("Event name: ")
        date = input("Date (YYYY-MM-DD HH:MM): ")
        price = self.ask_float("Ticket price: ")
        seats = self.ask_int("Total seats: ")
        event = self.service.add_event(
            self.current_user, name, date, price, seats)
        print(f"Event added with ID {event.event_id}.")

    def report_menu(self):
        """Admin: print the sales report and save it to a text file."""
        text = self.service.build_report(self.current_user)
        print("\n" + text)
        path = self.service.storage.write_text("sales_report.txt", text)
        print(f"Report saved to {path}")

    def add_user_menu(self):
        """Admin: create a normal or admin account."""
        username = input("New username: ")
        password = getpass("Password (min 6 characters): ")
        role = input("Role (user/admin) [user]: ").strip().lower() or "user"
        user = self.auth.register(username, password, role,
                                  acting_user=self.current_user)
        print(f"Account '{user.username}' created as {user.role}.")

    def list_users_menu(self):
        """Admin: list all accounts (never shows passwords)."""
        for user in self.auth.list_users(self.current_user):
            print(user)

    def change_password_menu(self):
        """Let the logged-in user change their own password."""
        old = getpass("Current password: ")
        new = getpass("New password (min 6 characters): ")
        self.current_user = self.auth.change_password(
            self.current_user, old, new)
        print("Password changed.")

    def register_menu(self):
        """Let a visitor create a normal user account."""
        username = input("Choose a username: ")
        password = getpass("Choose a password (min 6 characters): ")
        user = self.auth.register(username, password)
        print(f"Account '{user.username}' created. You can log in now.")

    def login_menu(self):
        """Ask for credentials (3 attempts) and set the current user."""
        for _ in range(MAX_LOGIN_ATTEMPTS):
            username = input("Username: ")
            password = getpass("Password: ")
            try:
                self.current_user = self.auth.login(username, password)
                print(f"\nWelcome, {self.current_user.username}!")
                return
            except AuthError as error:
                print(f"Error: {error}")
        print("Too many failed attempts.")

    def menu_items(self):
        """Return the (label, action) pairs allowed for the current role."""
        items = [("View events", self.show_events)]
        if self.current_user.is_admin():
            items += [("Add event", self.add_event_menu),
                      ("View all bookings", self.all_bookings_menu),
                      ("Cancel any booking", self.cancel_menu),
                      ("Sales report", self.report_menu),
                      ("Add user", self.add_user_menu),
                      ("List users", self.list_users_menu)]
        else:
            items += [("Book tickets", self.book_menu),
                      ("My bookings", self.my_bookings_menu),
                      ("Cancel my booking", self.cancel_menu)]
        items.append(("Change password", self.change_password_menu))
        return items

    @staticmethod
    def safe_call(action):
        """Run a menu action and show errors instead of crashing."""
        try:
            action()
        except (BookingError, StorageError, AuthError) as error:
            print(f"\nError: {error}")

    def session(self):
        """Show the role-specific menu until the user logs out."""
        while True:
            items = self.menu_items()
            role = "ADMIN" if self.current_user.role == ADMIN else "USER"
            print(f"\n=== TICKET BOOKING SYSTEM "
                  f"[{role}: {self.current_user.username}] ===")
            for number, (label, _) in enumerate(items, start=1):
                print(f"{number}. {label}")
            print("0. Log out")
            choice = input("Choose: ").strip()
            if choice == "0":
                print("Logged out.")
                break
            if choice.isdigit() and 1 <= int(choice) <= len(items):
                self.safe_call(items[int(choice) - 1][1])
            else:
                print("Invalid choice.")

    def run(self):
        """Show the start screen until the user chooses Exit."""
        while True:
            print("\n=== TICKET BOOKING SYSTEM ===")
            print("1. Log in")
            print("2. Register as new user")
            print("0. Exit")
            choice = input("Choose: ").strip()
            if choice == "0":
                print("Goodbye!")
                break
            if choice == "1":
                self.login_menu()
                if self.current_user is not None:
                    self.session()
                    self.current_user = None
            elif choice == "2":
                self.safe_call(self.register_menu)
            else:
                print("Invalid choice.")


def main():
    """Create the application objects and start the menu."""
    storage = JsonStorage()
    auth = AuthService(storage)
    try:
        if auth.ensure_default_admin():
            print(f"First start: admin account '{DEFAULT_ADMIN}' created "
                  f"with password '{DEFAULT_PASSWORD}'. Change it!")
    except StorageError as error:
        print(f"Error: {error}")
        return
    ui = ConsoleUI(BookingService(storage), auth)
    try:
        ui.run()
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye!")


if __name__ == "__main__":
    main()
