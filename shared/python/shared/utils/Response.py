import json

from shared.utils.HttpStatus import HttpStatus


class Response:
    @staticmethod
    def success(data, status_code: int = HttpStatus.OK) -> dict:
        return {
            "statusCode": status_code,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps(data, ensure_ascii=False)
        }

    @staticmethod
    def error(message: str, status_code: int = HttpStatus.BAD_REQUEST) -> dict:
        return {
            "statusCode": status_code,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": message}, ensure_ascii=False)
        }
