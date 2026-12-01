from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class Instrument:
    name: str
    category_id: int
    brand_id: int
    model: str
    price: float
    quantity: int
    id: Optional[int] = None
    last_update: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: dict) -> "Instrument":
        """Builds a Instrument from a DB row (a dict)."""
        return cls(
            id=row["id"],
            name=row["name"],
            category_id=row["category_id"],
            brand_id=row["brand_id"],
            model=row["model"],
            price=float(row["price"]),
            quantity=row["quantity"],
            last_update=row["last_update"],
        )

    def to_dict(self) -> dict:
        """Converts to a dict so it can be returned as JSON."""
        return {
            "id": self.id,
            "name": self.name,
            "category_id": self.category_id,
            "brand_id": self.brand_id,
            "model": self.model,
            "price": self.price,
            "quantity": self.quantity,
            "last_update": (
                self.last_update.isoformat() if self.last_update else None
            ),
        }
