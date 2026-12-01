from enum import IntEnum


class HttpStatus(IntEnum):
    """HTTP status codes used by handlers (IntEnum so it serializes as a plain number)."""
    OK = 200
    BAD_REQUEST = 400
    NOT_FOUND = 404
    METHOD_NOT_ALLOWED = 405
    INTERNAL_SERVER_ERROR = 500
