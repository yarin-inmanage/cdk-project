import json
import logging
from typing import Optional

from shared.utils.HttpStatus import HttpStatus
from shared.utils.Response import Response

from shared.utils.Database import DatabaseError


logger = logging.getLogger(__name__)


class BadRequestError(Exception):
    """The client sent something invalid -> HTTP 400."""


class BaseCRUDHandler:
    def __init__(self, manager):
        self.manager = manager

    def __call__(self, event, context):
        try:
            return self._dispatch(event)
        except BadRequestError as e:
            return Response.error(str(e), HttpStatus.BAD_REQUEST)
        except DatabaseError:
            return Response.error("Internal server error", HttpStatus.INTERNAL_SERVER_ERROR)
        except Exception:
            logger.exception("Unhandled error")
            return Response.error("Internal server error", HttpStatus.INTERNAL_SERVER_ERROR)

    def _dispatch(self, event: dict) -> dict:
        http_method = event.get("httpMethod")

        if http_method == "GET":
            return self.read(event)
        elif http_method == "POST":
            return self.create(event)
        elif http_method == "PUT":
            return self.update(event)
        elif http_method == "DELETE":
            return self.delete(event)
        return Response.error("Method not allowed", HttpStatus.METHOD_NOT_ALLOWED)

    # ---- shared helpers for subclasses ----

    @staticmethod
    def get_path_id(event: dict) -> Optional[int]:
        """Returns the {id} from the URL, or None if the URL has no id."""
        params = event.get("pathParameters") or {}
        raw_id = params.get("id")
        if raw_id is None:
            return None
        try:
            return int(raw_id)
        except ValueError:
            raise BadRequestError("id must be an integer")

    @staticmethod
    def get_json_body(event: dict) -> dict:
        """Parses the request body (a JSON string) into a dict."""
        raw = event.get("body")
        if not raw:
            raise BadRequestError("Missing request body")
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            raise BadRequestError("Body must be valid JSON")
        if not isinstance(body, dict):
            raise BadRequestError("Body must be a JSON object")
        return body

    # ---- to be implemented by subclasses ----

    def read(self, event: dict) -> dict:
        raise NotImplementedError()

    def create(self, event: dict) -> dict:
        raise NotImplementedError()

    def update(self, event: dict) -> dict:
        raise NotImplementedError()

    def delete(self, event: dict) -> dict:
        raise NotImplementedError()