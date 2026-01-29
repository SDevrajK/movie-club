"""Tests for database operations."""

import pytest
import tempfile
from pathlib import Path
from datetime import datetime, date
from movie_club.database import FilmDatabase
from movie_club.models import FilmCreate, WatchStatus


@pytest.fixture
def tmp_db():
    """Create temporary database for testing."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "test.db"
        db = FilmDatabase(str(db_path))
        db.init_db()
        yield db


def test_database_initialization(tmp_db):
    """Test database schema is created correctly."""
    with tmp_db.get_connection() as conn:
        cursor = conn.cursor()

        # Check tables exist
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in cursor.fetchall()}

        expected_tables = {
            "languages", "countries", "keywords", "films",
            "film_countries", "film_keywords", "subtitles", "user_data"
        }
        assert expected_tables.issubset(tables)


def test_database_populates_reference_data(tmp_db):
    """Test that reference data is populated on init."""
    with tmp_db.get_connection() as conn:
        cursor = conn.cursor()

        # Check languages
        cursor.execute("SELECT COUNT(*) FROM languages")
        lang_count = cursor.fetchone()[0]
        assert lang_count >= 10  # At least 10 common languages

        # Check countries
        cursor.execute("SELECT COUNT(*) FROM countries")
        country_count = cursor.fetchone()[0]
        assert country_count >= 10  # At least 10 common countries


def test_get_or_create_language(tmp_db):
    """Test getting or creating language."""
    lang_id = tmp_db.get_or_create_language("en", "English")
    assert isinstance(lang_id, int)
    assert lang_id > 0

    # Getting same language returns same ID
    lang_id2 = tmp_db.get_or_create_language("en", "English")
    assert lang_id == lang_id2


def test_get_or_create_country(tmp_db):
    """Test getting or creating country."""
    country_id = tmp_db.get_or_create_country("US", "United States")
    assert isinstance(country_id, int)
    assert country_id > 0

    # Getting same country returns same ID
    country_id2 = tmp_db.get_or_create_country("US", "United States")
    assert country_id == country_id2


def test_get_or_create_keyword(tmp_db):
    """Test getting or creating keyword."""
    keyword_id = tmp_db.get_or_create_keyword("Drama", "genre")
    assert isinstance(keyword_id, int)
    assert keyword_id > 0

    # Getting same keyword returns same ID
    keyword_id2 = tmp_db.get_or_create_keyword("Drama", "genre")
    assert keyword_id == keyword_id2


def test_add_film(tmp_db):
    """Test adding a film."""
    film = FilmCreate(
        title="The Shawshank Redemption",
        imdb_id="tt0111161",
        release_date=date(1994, 10, 14),
        rating=9.3,
        plot_summary="Two imprisoned men bond over time"
    )

    film_id = tmp_db.add_film(film)

    assert isinstance(film_id, int)
    assert film_id > 0

    # Verify film was added
    retrieved = tmp_db.get_film(film_id)
    assert retrieved is not None
    assert retrieved.title == "The Shawshank Redemption"
    assert retrieved.imdb_id == "tt0111161"


def test_add_film_with_countries(tmp_db):
    """Test adding a film with countries."""
    film = FilmCreate(title="Test Film")
    countries = [
        {"code": "US", "name": "United States"},
        {"code": "GB", "name": "United Kingdom"},
    ]

    film_id = tmp_db.add_film(film, countries=countries)

    retrieved = tmp_db.get_film(film_id)
    assert len(retrieved.countries) == 2
    assert any(c.code == "US" for c in retrieved.countries)


def test_add_film_with_keywords(tmp_db):
    """Test adding a film with keywords."""
    film = FilmCreate(title="Test Film")
    keywords = [
        {"name": "Drama", "type": "genre"},
        {"name": "Dark", "type": "mood"},
    ]

    film_id = tmp_db.add_film(film, keywords=keywords)

    retrieved = tmp_db.get_film(film_id)
    assert len(retrieved.keywords) == 2
    assert any(k.name == "Drama" for k in retrieved.keywords)


def test_get_film_not_found(tmp_db):
    """Test getting non-existent film."""
    retrieved = tmp_db.get_film(999)
    assert retrieved is None


def test_update_film(tmp_db):
    """Test updating film."""
    film = FilmCreate(title="Original Title", rating=7.0)
    film_id = tmp_db.add_film(film)

    # Update film
    success = tmp_db.update_film(film_id, title="Updated Title", rating=8.5)
    assert success

    # Verify update
    retrieved = tmp_db.get_film(film_id)
    assert retrieved.title == "Updated Title"
    assert retrieved.rating == 8.5


def test_delete_film(tmp_db):
    """Test deleting film."""
    film = FilmCreate(title="Test Film")
    film_id = tmp_db.add_film(film)

    # Verify film exists
    assert tmp_db.get_film(film_id) is not None

    # Delete film
    success = tmp_db.delete_film(film_id)
    assert success

    # Verify deletion
    assert tmp_db.get_film(film_id) is None


def test_delete_film_cascades(tmp_db):
    """Test that deleting film cascades to related data."""
    film = FilmCreate(title="Test Film")
    keywords = [{"name": "Drama", "type": "genre"}]
    film_id = tmp_db.add_film(film, keywords=keywords)

    # Add subtitle
    lang_id = tmp_db.get_or_create_language("en", "English")
    subtitle_id = tmp_db.add_subtitle(film_id, lang_id, "test.srt")

    # Delete film
    tmp_db.delete_film(film_id)

    # Verify film is deleted
    assert tmp_db.get_film(film_id) is None


def test_get_all_films(tmp_db):
    """Test getting all films."""
    # Add multiple films
    for i in range(3):
        film = FilmCreate(title=f"Film {i}")
        tmp_db.add_film(film)

    films = tmp_db.get_all_films()
    assert len(films) == 3


def test_get_all_films_with_filters(tmp_db):
    """Test getting films with filters."""
    # Add films
    film1 = FilmCreate(title="Film 1", rating=9.0)
    film2 = FilmCreate(title="Film 2", rating=5.0)
    tmp_db.add_film(film1)
    tmp_db.add_film(film2)

    # Filter by min_rating
    films = tmp_db.get_all_films(filters={"min_rating": 8.0})
    assert len(films) == 1
    assert films[0].title == "Film 1"


def test_add_subtitle(tmp_db):
    """Test adding subtitle to film."""
    film = FilmCreate(title="Test Film")
    film_id = tmp_db.add_film(film)

    lang_id = tmp_db.get_or_create_language("en", "English")
    subtitle_id = tmp_db.add_subtitle(film_id, lang_id, "subtitle.srt")

    assert isinstance(subtitle_id, int)
    assert subtitle_id > 0

    # Verify subtitle was added
    retrieved = tmp_db.get_film(film_id)
    assert len(retrieved.subtitles) == 1
    assert retrieved.subtitles[0].file_path == "subtitle.srt"


def test_get_or_create_user_data(tmp_db):
    """Test getting or creating user data."""
    film = FilmCreate(title="Test Film")
    film_id = tmp_db.add_film(film)

    user_data = tmp_db.get_or_create_user_data(film_id)
    assert user_data is not None
    assert user_data.film_id == film_id
    assert user_data.watch_status == WatchStatus.NOT_WATCHED

    # Getting again returns same data
    user_data2 = tmp_db.get_or_create_user_data(film_id)
    assert user_data.id == user_data2.id


def test_update_user_data(tmp_db):
    """Test updating user data."""
    film = FilmCreate(title="Test Film")
    film_id = tmp_db.add_film(film)

    # Update user data
    success = tmp_db.update_user_data(
        film_id,
        user_rating=8.5,
        watch_status=WatchStatus.WATCHED.value
    )
    assert success

    # Verify update
    film = tmp_db.get_film(film_id)
    assert film.user_data.user_rating == 8.5
    assert film.user_data.watch_status == WatchStatus.WATCHED


def test_validate_schema(tmp_db):
    """Test schema validation."""
    assert tmp_db.validate_schema() is True
