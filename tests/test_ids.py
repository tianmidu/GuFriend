import uuid

import pytest

from app.core.exceptions import BadRequestException
from app.utils.ids import parse_uuid


def test_parse_uuid_accepts_valid_string():
    value = uuid.uuid4()

    assert parse_uuid(str(value)) == value


def test_parse_uuid_rejects_invalid_string():
    with pytest.raises(BadRequestException):
        parse_uuid("not-a-uuid", "测试ID")
