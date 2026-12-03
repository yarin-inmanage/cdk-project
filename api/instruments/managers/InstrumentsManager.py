import time
from typing import Optional

from shared.utils.Database import Database
from entities.Instrument import Instrument


class InstrumentsManager:
    """Business logic and data access for instruments."""

    def __init__(self, db: Database):
        self.db = db
        self.table_name = "tb_instruments"

    def get_instruments(self, filters: Optional[dict] = None) -> list[Instrument]:
        """Returns instruments matching the supplied field filters."""
        allowed_filters = {
            "id",
            "name",
            "category_id",
            "brand_id",
            "model",
            "price",
            "quantity",
        }
        filters = filters or {}
        conditions = []
        values = []
        for key, value in filters.items():
            if key not in allowed_filters:
                raise ValueError(f"Unsupported instrument filter: {key}")
            if value is not None:
                conditions.append(f"{key} = %s")
                values.append(value)

        query = f"SELECT * FROM {self.table_name}"
        if conditions:
            query += f" WHERE {' AND '.join(conditions)}"
        rows = self.db.fetch_all(query, tuple(values))
        return [Instrument.from_row(row) for row in rows]

    def get_instrument(self, instrument_id: int) -> Optional[Instrument]:
        """Returns the instrument with the given id, or None if it does not exist."""
        query = f"SELECT * FROM {self.table_name} WHERE id=%s"
        row = self.db.fetch_one(query, (instrument_id,))
        return Instrument.from_row(row) if row else None

    def instrument_brand_exists(self, brand_id: int) -> bool:
        """Returns whether the instrument brand with the given id exists."""
        query = "SELECT id FROM tb_instrument_brands WHERE id=%s"
        return self.db.fetch_one(query, (brand_id,)) is not None

    def instrument_category_exists(self, category_id: int) -> bool:
        """Returns whether the instrument category with the given id exists."""
        query = "SELECT id FROM tb_instrument_categories WHERE id=%s"
        return self.db.fetch_one(query, (category_id,)) is not None


    def create_instrument(self, instrument: Instrument) -> int:
        """Creates a new instrument and returns its id."""
        instrument.last_update = instrument.last_update or int(time.time())
        query = (
            f"INSERT INTO {self.table_name} "
            "(name, category_id, brand_id, model, price, quantity, last_update) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)"
        )
        params = (
            instrument.name,
            instrument.category_id,
            instrument.brand_id,
            instrument.model,
            instrument.price,
            instrument.quantity,
            instrument.last_update,
        )
        return self.db.execute(query, params)

    def update_instrument(self, instrument: Instrument) -> Optional[Instrument]:
        """Updates an existing instrument; returns the updated instrument, or None if it does not exist."""
        if not self.get_instrument(instrument.id):
            return

        instrument.last_update = int(time.time())
        query = (
            f"UPDATE {self.table_name} "
            "SET name=%s, category_id=%s, brand_id=%s, model=%s, price=%s, quantity=%s, last_update=%s "
            "WHERE id=%s"
        )
        params = (
            instrument.name,
            instrument.category_id,
            instrument.brand_id,
            instrument.model,
            instrument.price,
            instrument.quantity,
            instrument.last_update,
            instrument.id,
        )
        return self.db.execute(query, params)

    def delete_instrument(self, instrument_id: int) -> None:
        """Deletes the instrument with the given id; returns None if it does not exist."""
        if not self.get_instrument(instrument_id):
            return None

        query = f"DELETE FROM {self.table_name} WHERE id=%s"
        params = (instrument_id,)
        return self.db.execute(query, params)