"""Input validation helpers for Movie Club."""

from datetime import datetime
from .models import WatchStatus


def validate_date(date_str: str, field_name: str = "date") -> bool:
    """Validate date string in YYYY-MM-DD format.

    Args:
        date_str: Date string to validate
        field_name: Name of field for error message

    Returns:
        True if valid

    Raises:
        ValueError: If date format is invalid
    """
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        raise ValueError(f"{field_name} must be in YYYY-MM-DD format")


def validate_rating(rating: float, field_name: str = "rating") -> bool:
    """Validate rating is 0-10.

    Args:
        rating: Rating value to validate
        field_name: Name of field for error message

    Returns:
        True if valid

    Raises:
        ValueError: If rating is out of range
    """
    if not (0 <= rating <= 10):
        raise ValueError(f"{field_name} must be between 0 and 10")
    return True


def validate_imdb_id(imdb_id: str) -> bool:
    """Validate IMDb ID format.

    Args:
        imdb_id: IMDb ID to validate (e.g., 'tt0111161')

    Returns:
        True if valid

    Raises:
        ValueError: If IMDb ID format is invalid
    """
    if not (imdb_id.startswith("tt") and len(imdb_id) >= 9 and imdb_id[2:].isdigit()):
        raise ValueError("IMDb ID must start with 'tt' followed by 7+ digits")
    return True


def validate_language_code(code: str) -> bool:
    """Validate ISO 639-1 language code.

    Args:
        code: Language code to validate

    Returns:
        True if valid

    Raises:
        ValueError: If code format is invalid
    """
    if not (len(code) == 2 and code.isalpha() and code.islower()):
        raise ValueError("Language code must be 2 lowercase letters (ISO 639-1)")
    return True


def validate_country_code(code: str) -> bool:
    """Validate ISO 3166-1 country code.

    Args:
        code: Country code to validate

    Returns:
        True if valid

    Raises:
        ValueError: If code format is invalid
    """
    if not (len(code) == 2 and code.isalpha() and code.isupper()):
        raise ValueError("Country code must be 2 uppercase letters (ISO 3166-1)")
    return True


def validate_watch_status(status: str) -> bool:
    """Validate watch status enum.

    Args:
        status: Watch status to validate

    Returns:
        True if valid

    Raises:
        ValueError: If status is not valid
    """
    valid_statuses = {s.value for s in WatchStatus}
    if status not in valid_statuses:
        raise ValueError(f"Watch status must be one of {valid_statuses}")
    return True
