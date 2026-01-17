"""
Serialization and deserialization utilities.
"""

import base64
import decimal
import json
import uuid
from datetime import date, datetime, time
from enum import Enum
from typing import Any, Dict, Optional, Type, TypeVar, Union

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class JSONEncoder(json.JSONEncoder):
    """Custom JSON encoder for handling special types."""

    def default(self, obj: Any) -> Any:
        """Convert special types to JSON serializable format."""
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif isinstance(obj, date):
            return obj.isoformat()
        elif isinstance(obj, time):
            return obj.isoformat()
        elif isinstance(obj, decimal.Decimal):
            return float(obj)
        elif isinstance(obj, uuid.UUID):
            return str(obj)
        elif isinstance(obj, bytes):
            return base64.b64encode(obj).decode("utf-8")
        elif isinstance(obj, Enum):
            return obj.value
        elif isinstance(obj, set):
            return list(obj)
        elif hasattr(obj, "dict"):
            return obj.dict()

        return super().default(obj)


def json_serialize(obj: Any, indent: Optional[int] = None) -> str:
    """
    Serialize object to JSON string.

    Args:
        obj: Object to serialize
        indent: JSON indentation

    Returns:
        JSON string
    """
    return json.dumps(obj, cls=JSONEncoder, indent=indent, ensure_ascii=False)


def json_deserialize(json_str: str) -> Any:
    """
    Deserialize JSON string.

    Args:
        json_str: JSON string

    Returns:
        Deserialized object
    """
    return json.loads(json_str)


def to_dict(obj: Any, exclude_none: bool = False, exclude_unset: bool = False) -> Dict:
    """
    Convert object to dictionary.

    Args:
        obj: Object to convert
        exclude_none: Exclude None values
        exclude_unset: Exclude unset values (for Pydantic models)

    Returns:
        Dictionary representation
    """
    if isinstance(obj, dict):
        return obj
    elif isinstance(obj, BaseModel):
        return obj.dict(exclude_none=exclude_none, exclude_unset=exclude_unset)
    elif hasattr(obj, "__dict__"):
        return obj.__dict__
    elif hasattr(obj, "dict"):
        return obj.dict()
    else:
        return dict(obj)


def from_dict(data: Dict, model_class: Type[T]) -> T:
    """
    Create model instance from dictionary.

    Args:
        data: Dictionary data
        model_class: Model class

    Returns:
        Model instance
    """
    return model_class(**data)


def serialize_datetime(dt: datetime) -> str:
    """
    Serialize datetime to ISO format string.

    Args:
        dt: Datetime object

    Returns:
        ISO format string
    """
    return dt.isoformat()


def deserialize_datetime(dt_str: str) -> datetime:
    """
    Deserialize ISO format string to datetime.

    Args:
        dt_str: ISO format string

    Returns:
        Datetime object
    """
    try:
        return datetime.fromisoformat(dt_str)
    except ValueError:
        # Try parsing with common formats
        formats = [
            "%Y-%m-%dT%H:%M:%S.%fZ",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(dt_str, fmt)
            except ValueError:
                continue

        raise ValueError(f"Could not parse datetime: {dt_str}")


def serialize_decimal(value: decimal.Decimal) -> Union[float, str]:
    """
    Serialize Decimal to float or string.

    Args:
        value: Decimal value

    Returns:
        Float or string representation
    """
    if value.is_nan():
        return "NaN"
    elif value.is_infinite():
        return "Infinity" if value > 0 else "-Infinity"
    else:
        return float(value)


def deserialize_decimal(value: Union[float, str, int]) -> decimal.Decimal:
    """
    Deserialize to Decimal.

    Args:
        value: Value to convert

    Returns:
        Decimal value
    """
    if isinstance(value, str):
        if value == "NaN":
            return decimal.Decimal("NaN")
        elif value == "Infinity":
            return decimal.Decimal("Infinity")
        elif value == "-Infinity":
            return decimal.Decimal("-Infinity")

    return decimal.Decimal(str(value))


def serialize_uuid(uuid_obj: uuid.UUID) -> str:
    """
    Serialize UUID to string.

    Args:
        uuid_obj: UUID object

    Returns:
        String representation
    """
    return str(uuid_obj)


def deserialize_uuid(uuid_str: str) -> uuid.UUID:
    """
    Deserialize string to UUID.

    Args:
        uuid_str: UUID string

    Returns:
        UUID object
    """
    return uuid.UUID(uuid_str)


def model_to_json(model: BaseModel, indent: Optional[int] = None) -> str:
    """
    Convert Pydantic model to JSON string.

    Args:
        model: Pydantic model
        indent: JSON indentation

    Returns:
        JSON string
    """
    return model.json(indent=indent, ensure_ascii=False)


def json_to_model(json_str: str, model_class: Type[T]) -> T:
    """
    Convert JSON string to Pydantic model.

    Args:
        json_str: JSON string
        model_class: Model class

    Returns:
        Model instance
    """
    return model_class.parse_raw(json_str)


def serialize_complex(obj: Any) -> Any:
    """
    Serialize complex object for storage or transmission.

    Args:
        obj: Object to serialize

    Returns:
        Serialized representation
    """
    if obj is None:
        return None
    elif isinstance(obj, (str, int, float, bool)):
        return obj
    elif isinstance(obj, (list, tuple)):
        return [serialize_complex(item) for item in obj]
    elif isinstance(obj, dict):
        return {key: serialize_complex(value) for key, value in obj.items()}
    elif isinstance(obj, BaseModel):
        return json.loads(obj.json())
    elif hasattr(obj, "__dict__"):
        return serialize_complex(obj.__dict__)
    else:
        return str(obj)


def deserialize_complex(data: Any, target_type: Optional[Type] = None) -> Any:
    """
    Deserialize complex data to object.

    Args:
        data: Data to deserialize
        target_type: Target type hint

    Returns:
        Deserialized object
    """
    if data is None:
        return None
    elif target_type is None:
        return data
    elif target_type in (str, int, float, bool):
        return target_type(data)
    elif target_type is dict:
        return {key: deserialize_complex(value) for key, value in data.items()}
    elif target_type is list:
        return [deserialize_complex(item) for item in data]
    elif isinstance(target_type, type) and issubclass(target_type, BaseModel):
        return target_type.parse_obj(data)
    else:
        # Try to instantiate with data
        try:
            return target_type(**data)
        except (TypeError, ValueError):
            return data
