from shared.utils.Database import Database
from managers.InstrumentsManager import InstrumentsManager
from handlers.InstrumentsHandler import InstrumentsHandler

_handler = InstrumentsHandler(InstrumentsManager(Database()))


def handler(event, context):
    return _handler(event, context)
