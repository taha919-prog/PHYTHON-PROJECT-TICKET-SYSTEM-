"""Unit tests for accounts, login and passwords.

Run with:  python -m unittest -v
"""

import tempfile
import unittest

from auth import AuthService
from models import ADMIN, USER, AuthError, BookingError
from storage import JsonStorage


class AuthServiceTests(unittest.TestCase):
    """Tests registration and login against a temporary data folder."""

    def setUp(self):
        """Create an empty data folder and the default admin."""
        self.folder = tempfile.TemporaryDirectory()
        self.storage = JsonStorage(self.folder.name)
        self.auth = AuthService(self.storage)
        self.auth.ensure_default_admin()
        self.admin = self.auth.login("admin", "admin123")

    def tearDown(self):
        """Remove the temporary folder."""
        self.folder.cleanup()

    def test_default_admin_is_created_only_once(self):
        """A second call must not create another admin."""
        self.assertFalse(self.auth.ensure_default_admin())
        self.assertEqual(len(self.storage.load_users()), 1)

    def test_login_success_and_failure(self):
        """Correct credentials work, wrong ones raise AuthError."""
        self.assertTrue(self.admin.is_admin())
        with self.assertRaises(AuthError):
            self.auth.login("admin", "wrong-password")
        with self.assertRaises(AuthError):
            self.auth.login("nobody", "admin123")

    def test_username_is_case_insensitive(self):
        """Logging in as 'ADMIN' finds the account 'admin'."""
        self.assertEqual(self.auth.login("ADMIN", "admin123").username,
                         "admin")

    def test_register_creates_normal_user(self):
        """Self-registration always gives the user role."""
        user = self.auth.register("carla", "secret99")
        self.assertEqual(user.role, USER)

    def test_duplicate_username_is_refused(self):
        """Two accounts cannot share a username."""
        self.auth.register("carla", "secret99")
        with self.assertRaises(AuthError):
            self.auth.register("Carla", "other-pass")

    def test_only_admin_can_create_admin(self):
        """Visitors and normal users cannot create admin accounts."""
        with self.assertRaises(AuthError):
            self.auth.register("evil", "secret99", ADMIN)
        user = self.auth.register("carla", "secret99")
        with self.assertRaises(AuthError):
            self.auth.register("evil", "secret99", ADMIN, acting_user=user)
        new_admin = self.auth.register(
            "boss", "secret99", ADMIN, acting_user=self.admin)
        self.assertTrue(new_admin.is_admin())

    def test_weak_password_and_bad_username_are_refused(self):
        """Passwords need 6+ characters, usernames 3+ safe characters."""
        with self.assertRaises(BookingError):
            self.auth.register("carla", "123")
        with self.assertRaises(BookingError):
            self.auth.register("a b", "secret99")

    def test_password_is_not_stored_in_plain_text(self):
        """The file contains a hash and salt, never the password."""
        with open(self.storage.users_file, encoding="utf-8") as handle:
            content = handle.read()
        self.assertNotIn("admin123", content)
        self.assertIn("password_hash", content)

    def test_change_password(self):
        """The new password works, the old one stops working."""
        self.auth.change_password(self.admin, "admin123", "new-secret")
        self.assertEqual(self.auth.login("admin", "new-secret").username,
                         "admin")
        with self.assertRaises(AuthError):
            self.auth.login("admin", "admin123")
        with self.assertRaises(AuthError):
            self.auth.change_password(self.admin, "bad-old", "another1")

    def test_only_admin_can_list_users(self):
        """Normal users cannot see the account list."""
        user = self.auth.register("carla", "secret99")
        with self.assertRaises(AuthError):
            self.auth.list_users(user)
        self.assertEqual(len(self.auth.list_users(self.admin)), 2)


if __name__ == "__main__":
    unittest.main()
