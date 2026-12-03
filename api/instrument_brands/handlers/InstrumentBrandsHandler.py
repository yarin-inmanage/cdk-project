from entities.InstrumentBrand import InstrumentBrand
from shared.handlers.BaseCRUDHandler import BaseCRUDHandler
from shared.handlers.BaseCRUDHandler import BadRequestError
from shared.utils.HttpStatus import HttpStatus
from shared.utils.Response import Response

class InstrumentBrandsHandler(BaseCRUDHandler):
    """Read-only example handler: GET /instrument-brand (list) and GET /instrument-brand/{id} (single)."""

    def read(self, event: dict):
        """GET instrument brands, optionally filtered by query-string fields."""
        instrument_id = self.get_path_id(event)
        if instrument_id is not None:
            instrument = self.manager.get_instrument_brand(instrument_id)
            if instrument is None:
                return Response.error(f"Instrument brand {instrument_id} not found", HttpStatus.NOT_FOUND)
            return Response.success(instrument.to_dict())

        filters = event.get("queryStringParameters") or {}
        if not isinstance(filters, dict):
            raise BadRequestError("Query parameters must be an object")

        allowed_filters = {"id", "name", "country"}
        unsupported_filters = set(filters) - allowed_filters
        if unsupported_filters:
            raise BadRequestError(
                f"Unsupported filters: {', '.join(sorted(unsupported_filters))}"
            )

        brands = self.manager.get_instrument_brands(filters)
        return Response.success([brand.to_dict() for brand in brands])

    def create(self, event: dict):
        """Create an instrument brand from a JSON-object or API Gateway JSON-string body."""
        raw_body = event.get("body")
        if isinstance(raw_body, dict):
            body = raw_body
        elif isinstance(raw_body, str):
            body = self.get_json_body(event)
        else:
            raise BadRequestError("Body must be a JSON object")

        required_fields = ["name"]
        missing_fields = [field for field in required_fields if field not in body]
        if missing_fields:
            raise BadRequestError(f"Missing required fields: {', '.join(missing_fields)}")

        instrument_brand = InstrumentBrand(
            name=body["name"],
            country=body["country"] if "country" in body else None,
            website_url=body["website_url"] if "website_url" in body else None,
        )

        brand_id = self.manager.create_instrument_brand(instrument_brand)

        if brand_id is None:
            return Response.error(f"Instrument brand could not be created", HttpStatus.INTERNAL_SERVER_ERROR)

        return Response.success(brand_id)

    def update(self, event: dict):
        """Update an instrument brand from a JSON-object or API Gateway JSON-string body."""
        raw_body = event.get("body")
        if isinstance(raw_body, dict):
            body = raw_body
        elif isinstance(raw_body, str):
            body = self.get_json_body(event)
        else:
            raise BadRequestError("Body must be a JSON object")

        brand_id = self.get_path_id(event)
        if brand_id is None:
            raise BadRequestError(f"Missing required fields: {', id'}")

        old_brand = self.manager.get_instrument_brand(brand_id)
        if old_brand is None:
            return Response.error(f"Instrument brand {brand_id} not found", HttpStatus.NOT_FOUND)

        instrument_brand = InstrumentBrand(
            name=body["name"] if "name" in body else old_brand.name,
            country=body["country"] if "country" in body else old_brand.country,
            website_url=body["website_url"] if "website_url" in body else old_brand.website_url,
            id=brand_id,
        )
        brand = self.manager.update_instrument_brand(instrument_brand)

        if brand is None:
            return Response.error(f"Instrument brand {brand_id} not found", HttpStatus.NOT_FOUND)

        return Response.success(brand.id)

    def delete(self, event: dict):
        """Delete an instrument brand by id."""
        # get_path_id raises BadRequestError (-> 400) if the id is not an integer
        brand_id = self.get_path_id(event)

        if brand_id is None:
            raise BadRequestError(f"Missing required fields: {', id'}")
        brand = self.manager.delete_instrument_brand(brand_id)
        if brand is None:
            return Response.error(f"Instrument brand {brand_id} not found", HttpStatus.NOT_FOUND)
        return Response.success(brand_id)
