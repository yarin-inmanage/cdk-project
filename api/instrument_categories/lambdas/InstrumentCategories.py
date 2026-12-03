from shared.utils.Database import Database
from managers.InstrumentCategoriesManager import InstrumentCategoriesManager
from handlers.InstrumentCategoriesHandler import InstrumentCategoriesHandler

_handler = InstrumentCategoriesHandler(InstrumentCategoriesManager(Database()))


def handler(event, context):
    return _handler(event, context)
