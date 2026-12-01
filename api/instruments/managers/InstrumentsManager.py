import time
from typing import Optional

from shared.utils.Database import Database
from entities.Instrument import Instrument


class InstrumentsManager:
    """Business logic and data access for instruments (read-only example)."""

    def __init__(self, db: Database):
        self.db = db
        self.table_name = "tb_instruments"

    def get_instruments(self) -> list[Instrument]:
        """Returns all instruments; an empty list when the table is empty."""
        query = f"SELECT * FROM {self.table_name}"
        rows = self.db.fetch_all(query)
        return [Instrument.from_row(row) for row in rows]

    def get_instrument(self, instrument_id: int) -> Optional[Instrument]:
        """Returns the instrument with the given id, or None if it does not exist."""
        query = f"SELECT * FROM {self.table_name} WHERE id=%s"
        params = (instrument_id,)
        row = self.db.fetch_one(query, params)
        return Instrument.from_row(row) if row else None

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
