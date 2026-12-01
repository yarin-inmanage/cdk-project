from shared.utils.Database import Database
from managers.BooksManager import BooksManager
from handlers.BooksHandler import BooksHandler

_handler = BooksHandler(BooksManager(Database()))


def handler(event, context):
    return _handler(event, context)
