from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class InstrumentCategory:
    name: str
    description: Optional[str] = None
    id: Optional[int] = None
    last_update: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: dict) -> "InstrumentCategory":
        """Builds a InstrumentCategory from a DB row (a dict)."""
        return cls(
            id=row["id"],
            name=row["name"],
            description=row["description"] if "description" in row.keys() else None,
            last_update=row["last_update"],
        )

    def to_dict(self) -> dict:
        """Converts to a dict so it can be returned as JSON."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "last_update": self.last_update,
        }
