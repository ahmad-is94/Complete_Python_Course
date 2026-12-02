"""Category CRUD service."""

from database import DatabaseManager
from models.category import Category
from utils.validators import require_non_empty


class CategoryService:
    """Manages product categories."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def get_all(self) -> list[Category]:
        """Return all categories sorted alphabetically."""
        rows = self._db.fetch_all(
            "SELECT id, name, description, created_at FROM categories ORDER BY name ASC"
        )
        return [Category.from_row(r) for r in rows]

    def create(self, name: str, description: str = "") -> int:
        """Create a new category."""
        clean_name = require_non_empty(name, "Category Name", max_length=100)
        clean_desc = (description or "").strip()[:255]
        return self._db.execute(
            "INSERT INTO categories (name, description) VALUES (%s, %s)",
            (clean_name, clean_desc or None),
        )

    def update(self, category_id: int, name: str, description: str = "") -> None:
        """Update an existing category."""
        clean_name = require_non_empty(name, "Category Name", max_length=100)
        clean_desc = (description or "").strip()[:255]
        self._db.execute(
            "UPDATE categories SET name = %s, description = %s WHERE id = %s",
            (clean_name, clean_desc or None, category_id),
        )

    def delete(self, category_id: int) -> None:
        """Delete a category (fails if products reference it)."""
        self._db.execute("DELETE FROM categories WHERE id = %s", (category_id,))
