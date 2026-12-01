from shared.handlers.BaseCRUDHandler import BaseCRUDHandler
from shared.utils.HttpStatus import HttpStatus
from shared.utils.Response import Response


class BooksHandler(BaseCRUDHandler):
    """Read-only example handler: GET /book (list) and GET /book/{id} (single)."""

    def read(self, event: dict):
        """GET -- return all books, or one book when the URL contains an id."""
        # get_path_id raises BadRequestError (-> 400) if the id is not an integer
        book_id = self.get_path_id(event)

        if book_id is None:
            books = self.manager.get_books()
            return Response.success([b.to_dict() for b in books])
        book = self.manager.get_book(book_id)
        if book is None:
            return Response.error(f"Book {book_id} not found", HttpStatus.NOT_FOUND)
        return Response.success(book.to_dict())

    # The base class raises NotImplementedError (-> 500) for unimplemented methods,
    # so we answer 405 explicitly for everything this example does not support.
    def create(self, event: dict): return Response.error("Method not allowed", HttpStatus.METHOD_NOT_ALLOWED)
    def update(self, event: dict): return Response.error("Method not allowed", HttpStatus.METHOD_NOT_ALLOWED)
    def delete(self, event: dict): return Response.error("Method not allowed", HttpStatus.METHOD_NOT_ALLOWED)
