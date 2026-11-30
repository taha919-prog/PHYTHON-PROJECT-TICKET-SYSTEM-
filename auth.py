"""User accounts and login for the Ticket Booking System.

AuthService creates accounts, checks passwords and changes them. Passwords
are never stored in plain text (see User.hash_password in models.py).
"""

from models import ADMIN, USER, AuthError, User

DEFAULT_ADMIN = "admin"
DEFAULT_PASSWORD = "admin123"


class AuthService:
    """Handles registration, login and password changes."""

    def __init__(self, storage):
        """Use the given storage object (e.g. JsonStorage)."""
        self.storage = storage

    def ensure_default_admin(self):
        """Create the first admin account if no users exist yet.

        Returns True if the default admin was created.
        """
        users = self.storage.load_users()
        if users:
            return False
        users.append(User.create(DEFAULT_ADMIN, DEFAULT_PASSWORD, ADMIN))
        self.storage.save_users(users)
        return True

    def register(self, username, password, role=USER, acting_user=None):
        """Create a new account and return it.

        Anyone may create a normal user; only an admin may create
        another admin.
        """
        if role == ADMIN and (acting_user is None
                              or not acting_user.is_admin()):
            raise AuthError("Only an admin can create admin accounts.")
        new_user = User.create(username, password, role)
        users = self.storage.load_users()
        if any(u.username == new_user.username for u in users):
            raise AuthError("That username is already taken.")
        users.append(new_user)
        self.storage.save_users(users)
        return new_user

    def login(self, username, password):
        """Return the User for valid credentials, else raise AuthError."""
        key = username.strip().lower()
        for user in self.storage.load_users():
            if user.username == key and user.check_password(password):
                return user
        raise AuthError("Invalid username or password.")

    def change_password(self, user, old_password, new_password):
        """Change a user's password after checking the old one."""
        users = self.storage.load_users()
        for stored in users:
            if stored.username == user.username:
                if not stored.check_password(old_password):
                    raise AuthError("Current password is wrong.")
                stored.set_password(new_password)
                self.storage.save_users(users)
                return stored
        raise AuthError("User account no longer exists.")

    def list_users(self, acting_user):
        """Return all accounts; only admins may see them."""
        if not acting_user.is_admin():
            raise AuthError("This action needs an admin.")
        return self.storage.load_users()
