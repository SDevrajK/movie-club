"""Tests for input validators."""

import pytest
from movie_club.validators import (
    validate_date, validate_rating, validate_imdb_id,
    validate_language_code, validate_country_code, validate_watch_status
)


def test_validate_date_valid():
    """Test date validation with valid format."""
    assert validate_date("2024-01-15") is True
    assert validate_date("1994-10-14") is True


def test_validate_date_invalid_format():
    """Test date validation with invalid format."""
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        validate_date("01/15/2024")

    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        validate_date("invalid-date")


def test_validate_date_custom_field_name():
    """Test date validation with custom field name."""
    with pytest.raises(ValueError, match="custom_field"):
        validate_date("invalid", "custom_field")


def test_validate_rating_valid():
    """Test rating validation with valid values."""
    assert validate_rating(0.0) is True
    assert validate_rating(5.0) is True
    assert validate_rating(10.0) is True
    assert validate_rating(9.3) is True


def test_validate_rating_invalid_range():
    """Test rating validation with invalid range."""
    with pytest.raises(ValueError, match="between 0 and 10"):
        validate_rating(-1.0)

    with pytest.raises(ValueError, match="between 0 and 10"):
        validate_rating(11.0)


def test_validate_imdb_id_valid():
    """Test IMDb ID validation with valid IDs."""
    assert validate_imdb_id("tt0111161") is True
    assert validate_imdb_id("tt1234567890") is True


def test_validate_imdb_id_invalid_format():
    """Test IMDb ID validation with invalid format."""
    with pytest.raises(ValueError, match="IMDb ID"):
        validate_imdb_id("0111161")  # Missing 'tt'

    with pytest.raises(ValueError, match="IMDb ID"):
        validate_imdb_id("tt123")  # Too short

    with pytest.raises(ValueError, match="IMDb ID"):
        validate_imdb_id("ab0111161")  # Wrong prefix


def test_validate_language_code_valid():
    """Test language code validation with valid codes."""
    assert validate_language_code("en") is True
    assert validate_language_code("fr") is True
    assert validate_language_code("ja") is True


def test_validate_language_code_invalid_format():
    """Test language code validation with invalid format."""
    with pytest.raises(ValueError, match="2 lowercase"):
        validate_language_code("eng")  # Too long

    with pytest.raises(ValueError, match="2 lowercase"):
        validate_language_code("EN")  # Uppercase

    with pytest.raises(ValueError, match="2 lowercase"):
        validate_language_code("e")  # Too short


def test_validate_country_code_valid():
    """Test country code validation with valid codes."""
    assert validate_country_code("US") is True
    assert validate_country_code("FR") is True
    assert validate_country_code("JP") is True


def test_validate_country_code_invalid_format():
    """Test country code validation with invalid format."""
    with pytest.raises(ValueError, match="2 uppercase"):
        validate_country_code("usa")  # Lowercase and too long

    with pytest.raises(ValueError, match="2 uppercase"):
        validate_country_code("us")  # Lowercase

    with pytest.raises(ValueError, match="2 uppercase"):
        validate_country_code("U")  # Too short


def test_validate_watch_status_valid():
    """Test watch status validation with valid statuses."""
    assert validate_watch_status("not_watched") is True
    assert validate_watch_status("watched") is True
    assert validate_watch_status("in_progress") is True
    assert validate_watch_status("wishlist") is True


def test_validate_watch_status_invalid():
    """Test watch status validation with invalid status."""
    with pytest.raises(ValueError, match="Watch status"):
        validate_watch_status("invalid_status")
