from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class Book:
    title: str
    author: str
    publication_year: int
    price: float
    id: Optional[int] = None
    last_update: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: dict) -> "Book":
        """Builds a Book from a DB row (a dict)."""
        return cls(
            id=row["id"],
            title=row["title"],
            author=row["author"],
            publication_year=int(row["publication_year"]),
            price=float(row["price"]),
            last_update=row["last_update"],
        )

    def to_dict(self) -> dict:
        """Converts to a dict so it can be returned as JSON."""
        return {
            "id": self.id,
            "title": self.title,
            "author": self.author,
            "publication_year": self.publication_year,
            "price": self.price,
            "last_update": (
                self.last_update.isoformat() if self.last_update else None
            ),
        }
