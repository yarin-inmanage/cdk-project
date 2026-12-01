from typing import Optional

from shared.utils.Database import Database
from entities.Instrument import Instrument
from mysql.opentelemetry.metrics import Instrument as inst


class InstrumentsManager:
    """Business logic and data access for instruments (read-only example)."""

    def __init__(self, db: Database):
        self.db = db
        self.table_name = "tb_instruments"

    def get_instruments(self) -> list[Instrument]:
        """Returns all instruments; an empty list when the table is empty."""
        query = "SELECT * FROM self.table_name"
        rows = self.db.fetch_all(query)
        return [Instrument.from_row(row) for row in rows]

    def get_instrument(self, instrument_id: int) -> Optional[Instrument]:
        """Returns the instrument with the given id, or None if it does not exist."""
        query = "SELECT * FROM self.table_name WHERE id=%s"
        params = (instrument_id,)
        row = self.db.fetch_one(query, params)
        return Instrument.from_row(row) if row else None
