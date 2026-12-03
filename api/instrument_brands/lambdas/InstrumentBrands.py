from shared.utils.Database import Database
from managers.InstrumentBrandsManager import InstrumentBrandsManager
from handlers.InstrumentBrandsHandler import InstrumentBrandsHandler

_handler = InstrumentBrandsHandler(InstrumentBrandsManager(Database()))


def handler(event, context):
    return _handler(event, context)
