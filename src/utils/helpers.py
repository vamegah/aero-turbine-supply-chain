"""
General helper functions for the AeroTurbine Solutions system.
"""

import hashlib
import json
import re
import time
import uuid
import random
from datetime import datetime
from decimal import Decimal
from functools import wraps
from typing import (
    Any,
    Callable,
    Dict,
    List,
    Optional,
    Tuple,
    TypeVar,
    Union,
)

T = TypeVar("T")
R = TypeVar("R")


def generate_id(prefix: str = "", length: int = 16) -> str:
    """
    Generate a unique ID with optional prefix.

    Args:
        prefix: Prefix for the ID
        length: Length of the random part

    Returns:
        Unique ID string
    """
    random_part = uuid.uuid4().hex[:length]
    if prefix:
        return f"{prefix}_{random_part}"
    return random_part


def format_timestamp(
    dt: Optional[datetime] = None, format_str: str = "%Y-%m-%d %H:%M:%S"
) -> str:
    """
    Format a datetime object as a string.

    Args:
        dt: Datetime object (defaults to now)
        format_str: Format string

    Returns:
        Formatted timestamp string
    """
    if dt is None:
        dt = datetime.utcnow()
    return dt.strftime(format_str)


def calculate_hash(
    data: Union[str, bytes, Dict, List], algorithm: str = "sha256"
) -> str:
    """
    Calculate hash of data.

    Args:
        data: Data to hash
        algorithm: Hash algorithm

    Returns:
        Hash string
    """
    if isinstance(data, dict) or isinstance(data, list):
        data = json.dumps(data, sort_keys=True).encode()
    elif isinstance(data, str):
        data = data.encode()

    hash_func = getattr(hashlib, algorithm, hashlib.sha256)
    return hash_func(data).hexdigest()


def sanitize_input(text: str, max_length: int = 1000) -> str:
    """
    Sanitize input text to prevent injection attacks.

    Args:
        text: Input text
        max_length: Maximum allowed length

    Returns:
        Sanitized text
    """
    if not text:
        return ""

    # Truncate to max length
    text = text[:max_length]

    # Remove potentially dangerous characters
    text = re.sub(r'[<>"\']', "", text)

    # Normalize whitespace
    text = " ".join(text.split())

    return text.strip()


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """
    Truncate text to specified length with optional suffix.

    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated

    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text

    truncated = text[: max_length - len(suffix)]
    if truncated.endswith(" "):
        truncated = truncated.rstrip()

    return truncated + suffix


def batch_items(items: List[T], batch_size: int) -> List[List[T]]:
    """
    Split items into batches of specified size.

    Args:
        items: List of items
        batch_size: Size of each batch

    Returns:
        List of batches
    """
    return [items[i : i + batch_size] for i in range(0, len(items), batch_size)]


def retry_with_backoff(
    func: Callable[..., T],
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    exceptions: Tuple = (Exception,),
    logger=None,
) -> Callable[..., T]:
    """
    Decorator for retrying function with exponential backoff.

    Args:
        func: Function to retry
        max_retries: Maximum number of retries
        base_delay: Base delay in seconds
        max_delay: Maximum delay in seconds
        exceptions: Exceptions to catch
        logger: Optional logger

    Returns:
        Decorated function
    """

    @wraps(func)
    def wrapper(*args, **kwargs):
        last_exception = None
        for attempt in range(max_retries + 1):
            try:
                if attempt > 0 and logger:
                    logger.info(f"Retry attempt {attempt} for {func.__name__}")
                return func(*args, **kwargs)
            except exceptions as e:
                last_exception = e
                if attempt == max_retries:
                    break

                # Calculate delay with exponential backoff and jitter
                delay = min(base_delay * (2**attempt), max_delay)
                jitter = delay * 0.1  # 10% jitter
                delay_with_jitter = delay + (jitter * (2 * random.random() - 1))

                if logger:
                    logger.warning(
                        f"Attempt {attempt + 1} failed for {func.__name__}: {e}. "
                        f"Retrying in {delay_with_jitter:.2f} seconds..."
                    )

                time.sleep(delay_with_jitter)

        raise last_exception or Exception(
            f"Function {func.__name__} failed after {max_retries} retries"
        )

    return wrapper


def measure_execution_time(func: Callable[..., R]) -> Callable[..., R]:
    """
    Decorator to measure function execution time.

    Args:
        func: Function to measure

    Returns:
        Decorated function
    """

    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.perf_counter()
        result = func(*args, **kwargs)
        end_time = time.perf_counter()
        execution_time = end_time - start_time

        if hasattr(func, "__self__"):  # Method
            class_name = func.__self__.__class__.__name__
            func_name = f"{class_name}.{func.__name__}"
        else:
            func_name = func.__name__

        print(f"{func_name} executed in {execution_time:.4f} seconds")
        return result

    return wrapper


def validate_email(email: str) -> bool:
    """
    Validate email address format.

    Args:
        email: Email address to validate

    Returns:
        True if valid, False otherwise
    """
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email))


def validate_phone(phone: str) -> bool:
    """
    Validate phone number format.

    Args:
        phone: Phone number to validate

    Returns:
        True if valid, False otherwise
    """
    # Remove all non-digit characters
    digits = re.sub(r"\D", "", phone)

    # Check if we have between 10 and 15 digits
    return 10 <= len(digits) <= 15


def format_currency(amount: Union[float, Decimal, int], currency: str = "USD") -> str:
    """
    Format amount as currency.

    Args:
        amount: Amount to format
        currency: Currency code

    Returns:
        Formatted currency string
    """
    if isinstance(amount, Decimal):
        amount = float(amount)

    currency_symbols = {
        "USD": "$",
        "EUR": "€",
        "GBP": "£",
        "JPY": "¥",
    }

    symbol = currency_symbols.get(currency, currency)

    # Format with commas and 2 decimal places
    formatted = f"{symbol}{amount:,.2f}"

    return formatted


def parse_json_safely(json_str: str, default: Any = None) -> Any:
    """
    Parse JSON string safely with default fallback.

    Args:
        json_str: JSON string to parse
        default: Default value if parsing fails

    Returns:
        Parsed JSON or default value
    """
    try:
        return json.loads(json_str)
    except (json.JSONDecodeError, TypeError):
        return default


def deep_merge_dicts(dict1: Dict, dict2: Dict) -> Dict:
    """
    Deep merge two dictionaries.

    Args:
        dict1: First dictionary
        dict2: Second dictionary

    Returns:
        Merged dictionary
    """
    result = dict1.copy()

    for key, value in dict2.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge_dicts(result[key], value)
        else:
            result[key] = value

    return result


def get_nested_value(data: Dict, path: str, default: Any = None) -> Any:
    """
    Get nested value from dictionary using dot notation.

    Args:
        data: Dictionary to search
        path: Dot-separated path
        default: Default value if path not found

    Returns:
        Value at path or default
    """
    keys = path.split(".")
    current = data

    for key in keys:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return default

    return current


def set_nested_value(data: Dict, path: str, value: Any) -> Dict:
    """
    Set nested value in dictionary using dot notation.

    Args:
        data: Dictionary to update
        path: Dot-separated path
        value: Value to set

    Returns:
        Updated dictionary
    """
    keys = path.split(".")
    current = data

    for i, key in enumerate(keys[:-1]):
        if key not in current or not isinstance(current[key], dict):
            current[key] = {}
        current = current[key]

    current[keys[-1]] = value
    return data


def flatten_dict(data: Dict, parent_key: str = "", sep: str = ".") -> Dict:
    """
    Flatten nested dictionary.

    Args:
        data: Dictionary to flatten
        parent_key: Parent key for recursion
        sep: Separator for keys

    Returns:
        Flattened dictionary
    """
    items = []

    for key, value in data.items():
        new_key = f"{parent_key}{sep}{key}" if parent_key else key

        if isinstance(value, dict):
            items.extend(flatten_dict(value, new_key, sep=sep).items())
        else:
            items.append((new_key, value))

    return dict(items)


def unflatten_dict(data: Dict, sep: str = ".") -> Dict:
    """
    Unflatten dictionary with dot notation keys.

    Args:
        data: Flattened dictionary
        sep: Separator used in keys

    Returns:
        Nested dictionary
    """
    result = {}

    for key, value in data.items():
        parts = key.split(sep)
        current = result

        for i, part in enumerate(parts[:-1]):
            if part not in current:
                current[part] = {}
            current = current[part]

        current[parts[-1]] = value

    return result


def generate_slug(text: str, max_length: int = 50) -> str:
    """
    Generate URL-friendly slug from text.

    Args:
        text: Text to convert to slug
        max_length: Maximum slug length

    Returns:
        Generated slug
    """
    # Convert to lowercase
    slug = text.lower()

    # Replace non-alphanumeric characters with hyphens
    slug = re.sub(r"[^a-z0-9]+", "-", slug)

    # Remove leading/trailing hyphens
    slug = slug.strip("-")

    # Truncate to max length
    if len(slug) > max_length:
        slug = slug[:max_length].rstrip("-")

    return slug


def pluralize(word: str, count: int) -> str:
    """
    Simple pluralization.

    Args:
        word: Word to pluralize
        count: Count to determine pluralization

    Returns:
        Pluralized word if count != 1
    """
    if count == 1:
        return word

    # Basic rules
    if word.endswith("y"):
        return word[:-1] + "ies"
    elif word.endswith(("s", "x", "z", "ch", "sh")):
        return word + "es"
    else:
        return word + "s"


def singularize(word: str) -> str:
    """
    Simple singularization.

    Args:
        word: Word to singularize

    Returns:
        Singular form
    """
    # Basic rules (reverse of pluralize)
    if word.endswith("ies"):
        return word[:-3] + "y"
    elif word.endswith(("ses", "xes", "zes", "ches", "shes")):
        return word[:-2]
    elif word.endswith("s"):
        return word[:-1]
    else:
        return word


def human_readable_size(size_bytes: int) -> str:
    """
    Convert bytes to human readable format.

    Args:
        size_bytes: Size in bytes

    Returns:
        Human readable size string
    """
    if size_bytes == 0:
        return "0 B"

    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    unit_index = 0

    while size_bytes >= 1024 and unit_index < len(units) - 1:
        size_bytes /= 1024.0
        unit_index += 1

    return f"{size_bytes:.2f} {units[unit_index]}"


def format_duration(seconds: float) -> str:
    """
    Format duration in seconds to human readable format.

    Args:
        seconds: Duration in seconds

    Returns:
        Formatted duration string
    """
    if seconds < 1:
        return f"{seconds * 1000:.0f}ms"

    hours, remainder = divmod(int(seconds), 3600)
    minutes, seconds = divmod(remainder, 60)

    parts = []
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if seconds > 0 or not parts:
        parts.append(f"{seconds}s")

    return " ".join(parts)


# (random is imported near top-level imports)
