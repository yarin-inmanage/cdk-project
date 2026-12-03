from entities.InstrumentCategory import 	InstrumentCategory
from shared.handlers.BaseCRUDHandler import BaseCRUDHandler
from shared.handlers.BaseCRUDHandler import BadRequestError
from shared.utils.HttpStatus import HttpStatus
from shared.utils.Response import Response

class InstrumentCategoriesHandler(BaseCRUDHandler):
    """Read-only example handler: GET /instrument-category (list) and GET /instrument-category/{id} (single)."""

    def read(self, event: dict):
        """GET instrument categories, optionally filtered by query-string fields."""
        category_id = self.get_path_id(event)
        if category_id is not None:
            category = self.manager.get_instrument_category(category_id)
            if category is None:
                return Response.error(f"Instrument category {category_id} not found", HttpStatus.NOT_FOUND)
            return Response.success(category.to_dict())

        filters = event.get("queryStringParameters") or {}
        if not isinstance(filters, dict):
            raise BadRequestError("Query parameters must be an object")

        allowed_filters = {"id", "name", "description"}
        unsupported_filters = set(filters) - allowed_filters
        if unsupported_filters:
            raise BadRequestError(
                f"Unsupported filters: {', '.join(sorted(unsupported_filters))}"
            )

        categories = self.manager.get_instrument_categories(filters)
        return Response.success([category.to_dict() for category in categories])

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

        instrument_category = InstrumentCategory(
            name=body["name"],
            description=body["description"] if "description" in body else None,
        )

        category_id = self.manager.create_instrument_category(instrument_category)

        if category_id is None:
            return Response.error(f"Instrument category could not be created", HttpStatus.INTERNAL_SERVER_ERROR)

        return Response.success(category_id)

    def update(self, event: dict):
        """Update an instrument brand from a JSON-object or API Gateway JSON-string body."""
        raw_body = event.get("body")
        if isinstance(raw_body, dict):
            body = raw_body
        elif isinstance(raw_body, str):
            body = self.get_json_body(event)
        else:
            raise BadRequestError("Body must be a JSON object")

        category_id = self.get_path_id(event)
        if category_id is None:
            raise BadRequestError(f"Missing required fields: {', id'}")

        old_category = self.manager.get_instrument_category(category_id)
        if old_category is None:
            return Response.error(f"Instrument category {category_id} not found", HttpStatus.NOT_FOUND)

        instrument_category = InstrumentCategory(
            name=body["name"] if "name" in body else old_category.name,
            description=body["description"] if "description" in body else old_category.description,
            id=category_id,
        )
        category = self.manager.update_instrument_category(instrument_category)

        if category is None:
            return Response.error(f"Instrument category {category_id} not found", HttpStatus.NOT_FOUND)

        return Response.success(category.id)

    def delete(self, event: dict):
        """Delete an instrument category by id."""
        # get_path_id raises BadRequestError (-> 400) if the id is not an integer
        category_id = self.get_path_id(event)

        if category_id is None:
            raise BadRequestError(f"Missing required fields: {', id'}")
        category = self.manager.delete_instrument_category(category_id)
        if category is None:
            return Response.error(f"Instrument category {category_id} not found", HttpStatus.NOT_FOUND)
        return Response.success(category_id)
