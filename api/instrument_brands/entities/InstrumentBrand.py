from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class InstrumentBrand:
    name: str
    country: str
    website_url: Optional[str] = None
    id: Optional[int] = None
    last_update: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: dict) -> "InstrumentBrand":
        """Builds a InstrumentBrand from a DB row (a dict)."""
        return cls(
            id=row["id"],
            name=row["name"],
            country=row["country"] if "country" in row.keys() else None,
            website_url=row["website_url"] if "website_url" in row.keys() else None,
            last_update=row["last_update"],
        )

    def to_dict(self) -> dict:
        """Converts to a dict so it can be returned as JSON."""
        return {
            "id": self.id,
            "name": self.name,
            "country": self.country,
            "website_url": self.website_url,
            "last_update": self.last_update,
        }
