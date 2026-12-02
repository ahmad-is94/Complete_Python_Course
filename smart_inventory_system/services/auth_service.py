"""Authentication service."""

from database import DatabaseManager
from models.user import User
from utils.security import hash_password, verify_password
from utils.validators import require_non_empty


class AuthService:
    """Handles user authentication against the users table."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def authenticate(self, username: str, password: str) -> User | None:
        """Verify username and password; return User if valid, else None."""
        clean_user = require_non_empty(username, "Username", max_length=50)
        clean_pass = require_non_empty(password, "Password")

        row = self._db.fetch_one(
            """
            SELECT id, username, password_hash, full_name, role, is_active, created_at
            FROM users
            WHERE username = %s
            """,
            (clean_user,),
        )
        if not row or not row["is_active"]:
            return None
        if not verify_password(clean_pass, row["password_hash"]):
            return None
        return User.from_row(row)

    def create_user(
        self,
        username: str,
        password: str,
        full_name: str,
        role: str = "staff",
    ) -> int:
        """Create a new user with a salted PBKDF2 password hash."""
        clean_user = require_non_empty(username, "Username", max_length=50)
        clean_pass = require_non_empty(password, "Password")
        clean_name = require_non_empty(full_name, "Full Name", max_length=100)
        if role not in ("admin", "staff"):
            raise ValueError("Role must be 'admin' or 'staff'.")

        pw_hash = hash_password(clean_pass)
        return self._db.execute(
            """
            INSERT INTO users (username, password_hash, full_name, role)
            VALUES (%s, %s, %s, %s)
            """,
            (clean_user, pw_hash, clean_name, role),
        )
