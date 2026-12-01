from shared.handlers.BaseCRUDHandler import BaseCRUDHandler
from shared.utils.HttpStatus import HttpStatus
from shared.utils.Response import Response


class InstrumentsHandler(BaseCRUDHandler):
    """Read-only example handler: GET /instrument (list) and GET /instrument/{id} (single)."""

    def read(self, event: dict):
        """GET -- return all instruments, or one instrument when the URL contains an id."""
        # get_path_id raises BadRequestError (-> 400) if the id is not an integer
        instrument_id = self.get_path_id(event)

        if instrument_id is None:
            instruments = self.manager.get_instruments()
            return Response.success([b.to_dict() for b in instruments])
        instrument = self.manager.get_instrument(instrument_id)
        if instrument is None:
            return Response.error(f"Instrument {instrument_id} not found", HttpStatus.NOT_FOUND)
        return Response.success(instrument.to_dict())

    # The base class raises NotImplementedError (-> 500) for unimplemented methods,
    # so we answer 405 explicitly for everything this example does not support.
    def create(self, event: dict): return Response.error("Method not allowed", HttpStatus.METHOD_NOT_ALLOWED)
    def update(self, event: dict): return Response.error("Method not allowed", HttpStatus.METHOD_NOT_ALLOWED)
    def delete(self, event: dict): return Response.error("Method not allowed", HttpStatus.METHOD_NOT_ALLOWED)
