from entities.Instrument import Instrument
from shared.handlers.BaseCRUDHandler import BaseCRUDHandler
from shared.handlers.BaseCRUDHandler import BadRequestError
from shared.utils.HttpStatus import HttpStatus
from shared.utils.Response import Response

class InstrumentsHandler(BaseCRUDHandler):

    def read(self, event: dict):
        """GET instruments, optionally filtered by query-string fields."""
        instrument_id = self.get_path_id(event)
        if instrument_id is not None:
            instrument = self.manager.get_instrument(instrument_id)
            if instrument is None:
                return Response.error(f"Instrument {instrument_id} not found", HttpStatus.NOT_FOUND)
            return Response.success(instrument.to_dict())

        filters = event.get("queryStringParameters") or {}
        if not isinstance(filters, dict):
            raise BadRequestError("Query parameters must be an object")

        allowed_filters = {"id", "name", "category_id", "brand_id", "model", "price", "quantity"}
        unsupported_filters = set(filters) - allowed_filters
        if unsupported_filters:
            raise BadRequestError(
                f"Unsupported filters: {', '.join(sorted(unsupported_filters))}"
            )

        instruments = self.manager.get_instruments(filters)
        return Response.success([instrument.to_dict() for instrument in instruments])

    def create(self, event: dict):
        """Create an instrument from a JSON-object or API Gateway JSON-string body."""
        raw_body = event.get("body")
        if isinstance(raw_body, dict):
            body = raw_body
        elif isinstance(raw_body, str):
            body = self.get_json_body(event)
        else:
            raise BadRequestError("Body must be a JSON object")

        required_fields = ("name", "category_id", "brand_id", "model", "price", "quantity")
        missing_fields = [field for field in required_fields if field not in body]
        if missing_fields:
            raise BadRequestError(f"Missing required fields: {', '.join(missing_fields)}")

        category_id = body["category_id"]
        if not self.manager.instrument_category_exists(category_id):
            return Response.error(f"Instrument category {category_id} not found", HttpStatus.NOT_FOUND)

        brand_id = body["brand_id"]
        if not self.manager.instrument_brand_exists(brand_id):
            return Response.error(f"Instrument brand {brand_id} not found", HttpStatus.NOT_FOUND)

        instrument = Instrument(
            name=body["name"],
            category_id=category_id,
            brand_id=brand_id,
            model=body["model"],
            price=body["price"],
            quantity=body["quantity"],
        )

        instrument_id = self.manager.create_instrument(instrument)

        if instrument_id is None:
            return Response.error(f"Instrument could not be created", HttpStatus.INTERNAL_SERVER_ERROR)

        return Response.success(instrument_id)

    def update(self, event: dict):
        """Update an instrument from a JSON-object or API Gateway JSON-string body."""
        raw_body = event.get("body")
        if isinstance(raw_body, dict):
            body = raw_body
        elif isinstance(raw_body, str):
            body = self.get_json_body(event)
        else:
            raise BadRequestError("Body must be a JSON object")

        instrument_id = self.get_path_id(event)
        if instrument_id is None:
            raise BadRequestError(f"Missing required fields: {', id'}")

        old_instrument = self.manager.get_instrument(instrument_id)
        if old_instrument is None:
            return Response.error(f"Instrument {instrument_id} not found", HttpStatus.NOT_FOUND)

        category_id = body["category_id"] if "category_id" in body else old_instrument.category_id
        if not self.manager.instrument_category_exists(category_id):
            return Response.error(f"Instrument category {category_id} not found", HttpStatus.NOT_FOUND)

        brand_id = body["brand_id"] if "brand_id" in body else old_instrument.brand_id
        if not self.manager.instrument_brand_exists(brand_id):
            return Response.error(f"Instrument brand {brand_id} not found", HttpStatus.NOT_FOUND)

        instrument = Instrument(
            name=body["name"] if "name" in body else old_instrument.name,
            category_id=category_id,
            brand_id=brand_id,
            model=body["model"] if "model" in body else old_instrument.model,
            price=body["price"] if "price" in body else old_instrument.price,
            quantity=body["quantity"] if "quantity" in body else old_instrument.quantity,
            id=instrument_id,
        )
        instrument = self.manager.update_instrument(instrument)

        if instrument is None:
            return Response.error(f"Instrument {instrument_id} not found", HttpStatus.NOT_FOUND)

        return Response.success(instrument_id)

    def delete(self, event: dict):
        """Delete an instrument by id."""
        # get_path_id raises BadRequestError (-> 400) if the id is not an integer
        instrument_id = self.get_path_id(event)

        if instrument_id is None:
            raise BadRequestError(f"Missing required fields: {', id'}")
        instrument = self.manager.delete_instrument(instrument_id)
        if instrument is None:
            return Response.error(f"Instrument {instrument_id} not found", HttpStatus.NOT_FOUND)
        return Response.success(instrument_id)
