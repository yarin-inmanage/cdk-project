from typing import Optional

from shared.utils.Database import Database
from entities.Book import Book


class BooksManager:
    """Business logic and data access for books (read-only example)."""

    def __init__(self, db: Database):
        self.db = db

    def get_books(self) -> list[Book]:
        """Returns all books; an empty list when the table is empty."""
        query = "SELECT id, title, author, publication_year, price, last_update FROM tb_books"
        rows = self.db.fetch_all(query)
        return [Book.from_row(row) for row in rows]

    def get_book(self, book_id: int) -> Optional[Book]:
        """Returns the book with the given id, or None if it does not exist."""
        query = "SELECT id, title, author, publication_year, price, last_update FROM tb_books WHERE id=%s"
        params = (book_id,)
        row = self.db.fetch_one(query, params)
        return Book.from_row(row) if row else None
