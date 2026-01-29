"""Tests for movie importer functionality."""

import pytest
import tempfile
from pathlib import Path
from movie_club.database import FilmDatabase
from movie_club.importer import MovieImporter


@pytest.fixture
def setup_importer():
    """Setup importer with temporary directories."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        external_drive = tmp_path / "external_drive"
        external_drive.mkdir()

        # Create required subdirectories
        (external_drive / "films").mkdir()
        (external_drive / "new_movies").mkdir()

        # Create database
        db_path = external_drive / "films.db"
        db = FilmDatabase(str(db_path))
        db.init_db()

        # Create importer
        importer = MovieImporter(db, str(external_drive), "new_movies")

        yield importer, external_drive, db


def test_importer_parse_filename_with_parentheses(setup_importer):
    """Test parsing filename with year in parentheses."""
    importer, _, _ = setup_importer

    title, year = importer.parse_filename("The Shawshank Redemption (1994).mkv")
    assert title == "The Shawshank Redemption"
    assert year == 1994


def test_importer_parse_filename_with_underscore(setup_importer):
    """Test parsing filename with underscore separator."""
    importer, _, _ = setup_importer

    title, year = importer.parse_filename("Inception_2010.mp4")
    assert title == "Inception"
    assert year == 2010


def test_importer_parse_filename_with_spaces(setup_importer):
    """Test parsing filename with spaces before year."""
    importer, _, _ = setup_importer

    title, year = importer.parse_filename("Pulp Fiction 1994.mkv")
    assert title == "Pulp Fiction"
    assert year == 1994


def test_importer_parse_filename_no_year(setup_importer):
    """Test parsing filename without year."""
    importer, _, _ = setup_importer

    title, year = importer.parse_filename("Unknown Movie.mkv")
    assert title == "Unknown Movie"
    assert year is None


def test_importer_parse_filename_with_underscores_in_title(setup_importer):
    """Test parsing filename with underscores in title."""
    importer, _, _ = setup_importer

    title, year = importer.parse_filename("The_Lord_of_the_Rings_2001.mkv")
    assert title == "The Lord of the Rings"
    assert year == 2001


def test_importer_collect_associated_files(setup_importer):
    """Test collecting associated files."""
    importer, external_drive, _ = setup_importer

    # Create test files
    movie_file = importer.new_movies_dir / "Movie_2020.mkv"
    subtitle_en = importer.new_movies_dir / "Movie_2020.en.srt"
    subtitle_fr = importer.new_movies_dir / "Movie_2020.fr.srt"
    poster = importer.new_movies_dir / "Movie_2020.poster.jpg"

    movie_file.touch()
    subtitle_en.touch()
    subtitle_fr.touch()
    poster.touch()

    associated = importer.collect_associated_files(movie_file)

    assert len(associated["movie"]) == 1
    assert len(associated["subtitles"]) == 2
    assert len(associated["posters"]) == 1


def test_importer_create_film_directory_with_year(setup_importer):
    """Test creating film directory with year."""
    importer, _, _ = setup_importer

    film_dir = importer.create_film_directory("Inception", 2010)

    assert film_dir.exists()
    assert film_dir.name == "Inception_2010"
    assert (importer.films_dir / "Inception_2010").exists()


def test_importer_create_film_directory_without_year(setup_importer):
    """Test creating film directory without year."""
    importer, _, _ = setup_importer

    film_dir = importer.create_film_directory("Unknown Movie", None)

    assert film_dir.exists()
    assert film_dir.name == "Unknown_Movie"


def test_importer_move_movie_file(setup_importer):
    """Test moving movie file."""
    importer, external_drive, _ = setup_importer

    # Create source file
    movie_file = importer.new_movies_dir / "Inception_2010.mp4"
    movie_file.write_text("dummy content")

    # Create destination directory
    dest_dir = importer.films_dir / "Inception_2010"
    dest_dir.mkdir()

    # Move file
    moved_path = importer.move_movie_file(movie_file, dest_dir, "Inception", 2010)

    assert not movie_file.exists()
    assert moved_path.exists()
    assert moved_path.name == "Inception_2010.mp4"


def test_importer_move_subtitle_files(setup_importer):
    """Test moving subtitle files."""
    importer, _, _ = setup_importer

    # Create source files
    subtitle_en = importer.new_movies_dir / "Inception_2010.en.srt"
    subtitle_fr = importer.new_movies_dir / "Inception_2010.fr.srt"
    subtitle_en.touch()
    subtitle_fr.touch()

    # Create destination directory
    dest_dir = importer.films_dir / "Inception_2010"
    dest_dir.mkdir()

    # Move files
    moved = importer.move_subtitle_files(
        [subtitle_en, subtitle_fr],
        dest_dir,
        "Inception",
        2010
    )

    assert len(moved) == 2
    assert not subtitle_en.exists()
    assert not subtitle_fr.exists()
    assert any("en" in p.name for p in moved)
    assert any("fr" in p.name for p in moved)


def test_importer_move_poster_file(setup_importer):
    """Test moving poster file."""
    importer, _, _ = setup_importer

    # Create source file
    poster = importer.new_movies_dir / "Inception_poster.jpg"
    poster.touch()

    # Create destination directory
    dest_dir = importer.films_dir / "Inception_2010"
    dest_dir.mkdir()

    # Move file
    moved_path = importer.move_poster_file(poster, dest_dir)

    assert not poster.exists()
    assert moved_path.exists()
    assert moved_path.name == "poster.jpg"


def test_importer_import_movie_basic(setup_importer):
    """Test importing a single movie."""
    importer, external_drive, db = setup_importer

    # Create movie file
    movie_file = importer.new_movies_dir / "Inception_2010.mkv"
    movie_file.write_text("dummy movie data")

    # Import
    film_id = importer.import_movie(movie_file)

    assert film_id is not None
    assert film_id > 0

    # Verify database entry
    film = db.get_film(film_id)
    assert film is not None
    assert film.title == "Inception"
    assert film.release_date.year == 2010


def test_importer_import_movie_with_subtitles(setup_importer):
    """Test importing movie with subtitles."""
    importer, external_drive, db = setup_importer

    # Create files
    movie_file = importer.new_movies_dir / "Inception_2010.mkv"
    subtitle = importer.new_movies_dir / "Inception_2010.en.srt"
    movie_file.write_text("movie")
    subtitle.write_text("subtitle")

    # Import
    film_id = importer.import_movie(movie_file)

    # Verify files moved
    assert not movie_file.exists()
    assert not subtitle.exists()

    # Verify structure
    film_dir = importer.films_dir / "Inception_2010"
    assert film_dir.exists()
    assert any(f.suffix == ".mkv" for f in film_dir.iterdir())
    assert any(f.suffix == ".srt" for f in film_dir.iterdir())


def test_importer_import_movie_with_poster(setup_importer):
    """Test importing movie with poster."""
    importer, external_drive, db = setup_importer

    # Create files (poster must have matching stem to be detected)
    movie_file = importer.new_movies_dir / "Inception_2010.mkv"
    poster = importer.new_movies_dir / "Inception_2010.jpg"
    movie_file.write_text("movie")
    poster.write_text("poster")

    # Import
    film_id = importer.import_movie(movie_file)

    # Verify poster moved
    assert not poster.exists()

    # Verify database entry has poster path
    film = db.get_film(film_id)
    assert film.poster_path is not None


def test_importer_scan_new_movies(setup_importer):
    """Test scanning for new movies."""
    importer, external_drive, _ = setup_importer

    # Create movie files
    (importer.new_movies_dir / "Movie1_2020.mkv").touch()
    (importer.new_movies_dir / "Movie2_2021.mp4").touch()
    (importer.new_movies_dir / "README.txt").touch()  # Not a movie

    movies = importer.scan_new_movies()

    assert len(movies) == 2
    assert all(m.suffix in MovieImporter.MOVIE_EXTENSIONS for m in movies)


def test_importer_process_all_dry_run(setup_importer):
    """Test dry-run mode."""
    importer, external_drive, db = setup_importer

    # Create movie files
    (importer.new_movies_dir / "Movie1_2020.mkv").write_text("movie1")
    (importer.new_movies_dir / "Movie2_2021.mp4").write_text("movie2")

    # Process with dry-run
    results = importer.process_all(dry_run=True)

    # Files should still exist
    assert (importer.new_movies_dir / "Movie1_2020.mkv").exists()
    assert (importer.new_movies_dir / "Movie2_2021.mp4").exists()

    # But should be listed as imported
    assert len(results["imported"]) == 2
    assert len(results["failed"]) == 0


def test_importer_process_all(setup_importer):
    """Test processing all movies."""
    importer, external_drive, db = setup_importer

    # Create movie files
    (importer.new_movies_dir / "Inception_2010.mkv").write_text("movie1")
    (importer.new_movies_dir / "Inception_2010.en.srt").write_text("subtitle")
    (importer.new_movies_dir / "BadFile.xyz").write_text("not a movie")

    # Process
    results = importer.process_all(dry_run=False)

    # Verify results
    assert len(results["imported"]) == 1
    assert len(results["failed"]) == 0

    # Verify database
    films = db.get_all_films()
    assert len(films) == 1
    assert films[0].title == "Inception"


def test_importer_process_all_with_minimal_filename(setup_importer):
    """Test handling of minimal filenames."""
    importer, external_drive, db = setup_importer

    # Create file with minimal name (no year)
    (importer.new_movies_dir / "xyz123.mkv").write_text("movie")

    # Process
    results = importer.process_all(dry_run=False)

    # Parser is lenient and accepts any non-extension part as title
    assert len(results["imported"]) == 1
    assert results["imported"][0]["title"] == "xyz123"
    assert results["imported"][0]["year"] is None


def test_importer_handles_special_characters(setup_importer):
    """Test handling of special characters in filenames."""
    importer, _, _ = setup_importer

    title, year = importer.parse_filename("Amélie (2001).mkv")
    assert title == "Amélie"
    assert year == 2001

    title, year = importer.parse_filename("Café_Society_2016.mkv")
    assert title == "Café Society"
    assert year == 2016
