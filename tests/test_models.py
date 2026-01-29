"""Tests for Pydantic models."""

import pytest
from datetime import date, datetime
from movie_club.models import (
    Language, Country, Keyword, Subtitle, UserData, Film, FilmCreate,
    WatchStatus, KeywordType
)


def test_language_model_valid():
    """Test valid language model."""
    lang = Language(id=1, code="en", name="English")
    assert lang.code == "en"
    assert lang.name == "English"


def test_language_model_invalid_code():
    """Test language model with invalid code."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Language(id=1, code="eng", name="English")  # Too long

    with pytest.raises(ValidationError):
        Language(id=1, code="EN", name="English")  # Uppercase


def test_country_model_valid():
    """Test valid country model."""
    country = Country(id=1, code="US", name="United States")
    assert country.code == "US"
    assert country.name == "United States"


def test_country_model_invalid_code():
    """Test country model with invalid code."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Country(id=1, code="usa", name="United States")  # Too long

    with pytest.raises(ValidationError):
        Country(id=1, code="us", name="United States")  # Lowercase


def test_keyword_model():
    """Test keyword model."""
    keyword = Keyword(id=1, name="Drama", type=KeywordType.GENRE)
    assert keyword.name == "Drama"
    assert keyword.type == KeywordType.GENRE


def test_keyword_model_default_type():
    """Test keyword model with default type."""
    keyword = Keyword(id=1, name="Dark")
    assert keyword.type == KeywordType.TOPIC


def test_subtitle_model():
    """Test subtitle model."""
    now = datetime.now()
    subtitle = Subtitle(
        id=1,
        film_id=1,
        language_id=1,
        file_path="subtitle.srt",
        source="manual",
        added_date=now
    )
    assert subtitle.file_path == "subtitle.srt"
    assert subtitle.source == "manual"


def test_subtitle_model_invalid_source():
    """Test subtitle model with invalid source."""
    now = datetime.now()
    with pytest.raises(ValueError, match="Source must be"):
        Subtitle(
            id=1,
            film_id=1,
            language_id=1,
            file_path="subtitle.srt",
            source="invalid",
            added_date=now
        )


def test_user_data_model():
    """Test user data model."""
    now = datetime.now()
    user_data = UserData(
        id=1,
        film_id=1,
        watch_status=WatchStatus.WATCHED,
        added_date=now,
        last_updated=now
    )
    assert user_data.watch_status == WatchStatus.WATCHED


def test_user_data_model_invalid_rating():
    """Test user data model with invalid rating."""
    now = datetime.now()
    with pytest.raises(ValueError, match="User rating"):
        UserData(
            id=1,
            film_id=1,
            user_rating=15.0,  # Too high
            added_date=now,
            last_updated=now
        )


def test_film_model_valid():
    """Test valid film model."""
    film = Film(
        id=1,
        title="Test Film",
        imdb_id="tt0111161",
        rating=9.0,
        added_date=datetime.now()
    )
    assert film.title == "Test Film"
    assert film.imdb_id == "tt0111161"


def test_film_model_invalid_imdb_id():
    """Test film model with invalid IMDb ID."""
    with pytest.raises(ValueError, match="IMDb ID"):
        Film(
            id=1,
            title="Test Film",
            imdb_id="invalid",
            added_date=datetime.now()
        )


def test_film_model_invalid_rating():
    """Test film model with invalid rating."""
    with pytest.raises(ValueError, match="Rating"):
        Film(
            id=1,
            title="Test Film",
            rating=11.0,  # Too high
            added_date=datetime.now()
        )


def test_film_create_model_valid():
    """Test valid FilmCreate model."""
    film = FilmCreate(
        title="Test Film",
        imdb_id="tt0111161",
        rating=9.0
    )
    assert film.title == "Test Film"
    assert film.imdb_id == "tt0111161"
    assert film.rating == 9.0


def test_film_create_model_defaults():
    """Test FilmCreate model with defaults."""
    film = FilmCreate(title="Test Film")
    assert film.title == "Test Film"
    assert film.imdb_id is None
    assert film.rating is None


def test_watch_status_enum():
    """Test WatchStatus enum."""
    assert WatchStatus.NOT_WATCHED.value == "not_watched"
    assert WatchStatus.WATCHED.value == "watched"
    assert WatchStatus.IN_PROGRESS.value == "in_progress"
    assert WatchStatus.WISHLIST.value == "wishlist"


def test_keyword_type_enum():
    """Test KeywordType enum."""
    assert KeywordType.GENRE.value == "genre"
    assert KeywordType.THEME.value == "theme"
    assert KeywordType.MOOD.value == "mood"
    assert KeywordType.TOPIC.value == "topic"


def test_film_with_relations():
    """Test Film model with all relations."""
    now = datetime.now()
    film = Film(
        id=1,
        title="Test Film",
        added_date=now,
        countries=[
            {"id": 1, "code": "US", "name": "United States"},
            {"id": 2, "code": "UK", "name": "United Kingdom"},
        ],
        keywords=[
            {"id": 1, "name": "Drama", "type": "genre"},
        ]
    )
    assert len(film.countries) == 2
    assert len(film.keywords) == 1
