"""Identifier parsing helpers."""

from uuid import UUID

from app.core.exceptions import BadRequestException


def parse_uuid(value: str | UUID, field_name: str = "id") -> UUID:
    """Parse a UUID string and convert invalid input into a business error."""
    if isinstance(value, UUID):
        return value
    try:
        return UUID(str(value))
    except (TypeError, ValueError, AttributeError):
        raise BadRequestException(f"无效的{field_name}")
