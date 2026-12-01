"""Enum for API Gateway platform identifiers."""
from enum import Enum


class Platform(Enum):
    """Available API platforms -- used as the {platform} segment in /api/{platform}/{version}/."""
    WEBSITE = "website"
    MOBILE = "mobile"
    SERVER = "server"
