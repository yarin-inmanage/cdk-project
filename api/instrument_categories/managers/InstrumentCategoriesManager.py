import time
from typing import Optional

from shared.utils.Database import Database
from entities.InstrumentCategory import InstrumentCategory


class InstrumentCategoriesManager:
    """Business logic and data access for instrument categories."""

    def __init__(self, db: Database):
        self.db = db
        self.table_name = "tb_instrument_categories"

    def get_instrument_categories(self, filters: Optional[dict] = None) -> list[InstrumentCategory]:
        """Returns instrument categories matching the supplied field filters."""
        allowed_filters = {
            "id",
            "name",
        }
        filters = filters or {}
        conditions = []
        values = []
        for key, value in filters.items():
            if key not in allowed_filters:
                raise ValueError(f"Unsupported category filter: {key}")
            if value is not None:
                conditions.append(f"{key} = %s")
                values.append(value)

        query = f"SELECT * FROM {self.table_name}"
        if conditions:
            query += f" WHERE {' AND '.join(conditions)}"
        rows = self.db.fetch_all(query, tuple(values))
        return [InstrumentCategory.from_row(row) for row in rows]

    def get_instrument_category(self, category_id: int) -> Optional[InstrumentCategory]:
        """Returns the instrument category with the given id, or None if it does not exist."""
        query = f"SELECT * FROM {self.table_name} WHERE id=%s"
        row = self.db.fetch_one(query, (category_id,))
        return InstrumentCategory.from_row(row) if row else None

    def create_instrument_category(self, category: InstrumentCategory) -> int:
        """Creates a new instrument category and returns its id."""
        category.last_update = category.last_update or int(time.time())
        query = (
            f"INSERT INTO {self.table_name} "
            "(name, description, last_update) "
            "VALUES (%s, %s, %s)"
        )
        params = (
            category.name,
            category.description if category.description is not None else None,
            category.last_update,
        )
        return self.db.execute(query, params)

    def update_instrument_category(self, category: InstrumentCategory) -> Optional[InstrumentCategory]:
        """Updates an existing instrument category; returns the updated category, or None if it does not exist."""
        if not self.get_instrument_category(category.id):
            return None

        category.last_update = int(time.time())
        query = (
            f"UPDATE {self.table_name} "
            "SET name=%s, description=%s, last_update=%s "
            "WHERE id=%s"
        )
        params = (
            category.name,
            category.description if category.description is not None else None,
            category.last_update,
            category.id,
        )
        if not self.db.execute_update(query, params):
            return None
        return self.get_instrument_category(category.id)

    def delete_instrument_category(self, category_id: int) -> None:
        """Deletes the instrument category with the given id; returns None if it does not exist."""
        if not self.get_instrument_category(category_id):
            return None

        query = f"DELETE FROM {self.table_name} WHERE id=%s"
        params = (category_id,)
        return self.db.execute(query, params)