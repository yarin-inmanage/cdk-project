import time
from typing import Optional

from shared.utils.Database import Database
from entities.InstrumentBrand import InstrumentBrand


class InstrumentBrandsManager:
    """Business logic and data access for instrument brands."""

    def __init__(self, db: Database):
        self.db = db
        self.table_name = "tb_instrument_brands"

    def get_instrument_brands(self, filters: Optional[dict] = None) -> list[InstrumentBrand]:
        """Returns instrument brands matching the supplied field filters."""
        allowed_filters = {
            "id",
            "name",
            "country",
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
        return [InstrumentBrand.from_row(row) for row in rows]

    def get_instrument_brand(self, brand_id: int) -> Optional[InstrumentBrand]:
        """Returns the instrument brand with the given id, or None if it does not exist."""
        query = f"SELECT * FROM {self.table_name} WHERE id=%s"
        row = self.db.fetch_one(query, (brand_id,))
        return InstrumentBrand.from_row(row) if row else None

    def create_instrument_brand(self, brand: InstrumentBrand) -> int:
        """Creates a new instrument brand and returns its id."""
        brand.last_update = brand.last_update or int(time.time())
        query = (
            f"INSERT INTO {self.table_name} "
            "(name, country, website_url, last_update) "
            "VALUES (%s, %s, %s, %s)"
        )
        params = (
            brand.name,
            brand.country,
            brand.website_url,
            brand.last_update,
        )
        return self.db.execute(query, params)

    def update_instrument_brand(self, brand: InstrumentBrand) -> Optional[InstrumentBrand]:
        """Updates an existing instrument brand; returns the updated brand, or None if it does not exist."""
        if not self.get_instrument_brand(brand.id):
            return None

        brand.last_update = int(time.time())
        query = (
            f"UPDATE {self.table_name} "
            "SET name=%s, country=%s, website_url=%s, last_update=%s "
            "WHERE id=%s"
        )
        params = (
            brand.name,
            brand.country,
            brand.website_url,
            brand.last_update,
            brand.id,
        )
        if not self.db.execute_update(query, params):
            return None
        return self.get_instrument_brand(brand.id)

    def delete_instrument_brand(self, brand_id: int) -> None:
        """Deletes the instrument brand with the given id; returns None if it does not exist."""
        if not self.get_instrument_brand(brand_id):
            return None

        query = f"DELETE FROM {self.table_name} WHERE id=%s"
        params = (brand_id,)
        return self.db.execute(query, params)