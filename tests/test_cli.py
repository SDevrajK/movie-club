"""Tests for CLI commands."""

import pytest
import tempfile
from datetime import date
from pathlib import Path
from typer.testing import CliRunner
from movie_club.cli import app
from movie_club.database import FilmDatabase
from movie_club.models import WatchStatus

runner = CliRunner()


@pytest.fixture
def setup_db(tmp_path, monkeypatch):
    """Setup temporary database for testing."""
    monkeypatch.chdir(tmp_path)

    # Create pyproject.toml to establish project root
    (tmp_path / "pyproject.toml").write_text("[build-system]\n")

    db_path = tmp_path / "data" / "films.db"
    db_path.parent.mkdir(parents=True)

    db = FilmDatabase(str(db_path))
    db.init_db()

    # Create config directory
    config_dir = tmp_path / "configs"
    config_dir.mkdir()

    return db, tmp_path


def test_cli_init(setup_db):
    """Test movie init command."""
    db, tmp_path = setup_db
    result = runner.invoke(app, ["init"])

    assert result.exit_code == 0
    assert "initialized" in result.stdout.lower()
    assert (tmp_path / "data" / "films.db").exists()


def test_cli_config_show(setup_db):
    """Test movie config show command."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    result = runner.invoke(app, ["config", "show"])

    assert result.exit_code == 0
    assert "database" in result.stdout
    assert "display" in result.stdout


def test_cli_config_set_get(setup_db):
    """Test movie config set and get commands."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Set a config value
    result = runner.invoke(app, ["config", "set", "storage.external_drive_path", "/tmp/test"])
    assert result.exit_code == 0
    assert "updated" in result.stdout.lower()

    # Get the config value
    result = runner.invoke(app, ["config", "get", "storage.external_drive_path"])
    assert result.exit_code == 0
    assert "/tmp/test" in result.stdout


def test_cli_add_basic(setup_db):
    """Test movie add command with basic options."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    result = runner.invoke(app, [
        "add", "Test Film",
        "--imdb-id", "tt0111161",
        "--year", "1994",
        "--rating", "9.3"
    ])

    assert result.exit_code == 0
    assert "added with ID" in result.stdout


def test_cli_add_with_metadata(setup_db):
    """Test movie add command with language, countries, and keywords."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    result = runner.invoke(app, [
        "add", "Amélie",
        "--language", "fr",
        "--countries", "FR",
        "--keywords", "Comedy,Romance,Fantasy",
        "--year", "2001",
        "--rating", "8.3"
    ])

    assert result.exit_code == 0
    assert "added with ID" in result.stdout


def test_cli_add_invalid_imdb_id(setup_db):
    """Test movie add command with invalid IMDb ID."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    result = runner.invoke(app, [
        "add", "Test Film",
        "--imdb-id", "invalid"
    ])

    assert result.exit_code == 1
    assert "imdb id" in result.stdout.lower()


def test_cli_add_invalid_rating(setup_db):
    """Test movie add command with invalid rating."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    result = runner.invoke(app, [
        "add", "Test Film",
        "--rating", "15.0"
    ])

    assert result.exit_code == 1
    assert "rating" in result.stdout.lower()


def test_cli_add_invalid_language_code(setup_db):
    """Test movie add command with invalid language code."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    result = runner.invoke(app, [
        "add", "Test Film",
        "--language", "eng"  # Too long
    ])

    assert result.exit_code == 1
    assert "language" in result.stdout.lower()


def test_cli_list_basic(setup_db):
    """Test movie list command."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Add a film
    runner.invoke(app, ["add", "Test Film", "--rating", "8.0"])

    result = runner.invoke(app, ["list"])

    assert result.exit_code == 0
    assert "Test Film" in result.stdout or "Films" in result.stdout


def test_cli_list_with_filters(setup_db):
    """Test movie list command with filters."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Add films with different ratings
    runner.invoke(app, ["add", "Film A", "--rating", "9.0"])
    runner.invoke(app, ["add", "Film B", "--rating", "5.0"])

    # Filter by min rating
    result = runner.invoke(app, ["list", "--min-rating", "8.0"])

    assert result.exit_code == 0
    # Result should show only Film A
    assert "Film A" in result.stdout or "Total: 1" in result.stdout


def test_cli_list_with_sorting(setup_db):
    """Test movie list command with sorting."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Add films
    runner.invoke(app, ["add", "Film A", "--rating", "5.0"])
    runner.invoke(app, ["add", "Film B", "--rating", "9.0"])

    # Sort by rating descending
    result = runner.invoke(app, ["list", "--sort-by", "rating", "--order", "desc"])

    assert result.exit_code == 0


def test_cli_show(setup_db):
    """Test movie show command."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Add a film
    result = runner.invoke(app, ["add", "Test Film", "--imdb-id", "tt1234567"])
    assert result.exit_code == 0

    # Show the film
    result = runner.invoke(app, ["show", "1"])

    assert result.exit_code == 0
    assert "Test Film" in result.stdout


def test_cli_show_not_found(setup_db):
    """Test movie show command with non-existent ID."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    result = runner.invoke(app, ["show", "999"])

    assert result.exit_code == 1
    assert "not found" in result.stdout.lower()


def test_cli_update(setup_db):
    """Test movie update command."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Add a film
    runner.invoke(app, ["add", "Original Title", "--rating", "7.0"])

    # Update the film
    result = runner.invoke(app, [
        "update", "1",
        "--title", "Updated Title",
        "--rating", "8.5"
    ])

    assert result.exit_code == 0
    assert "updated" in result.stdout.lower()

    # Verify update
    result = runner.invoke(app, ["show", "1"])
    assert "Updated Title" in result.stdout


def test_cli_update_with_keywords(setup_db):
    """Test movie update command with keywords."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Add a film
    runner.invoke(app, ["add", "Test Film", "--keywords", "Drama"])

    # Update keywords
    result = runner.invoke(app, [
        "update", "1",
        "--keywords", "Drama,Thriller,Mystery"
    ])

    assert result.exit_code == 0


def test_cli_watch(setup_db):
    """Test movie watch command."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Add a film
    runner.invoke(app, ["add", "Test Film"])

    # Mark as watched
    result = runner.invoke(app, [
        "watch", "1",
        "--status", "watched",
        "--rating", "8.5",
        "--notes", "Great film!"
    ])

    assert result.exit_code == 0
    assert "watched" in result.stdout.lower()


def test_cli_watch_invalid_status(setup_db):
    """Test movie watch command with invalid status."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Add a film
    runner.invoke(app, ["add", "Test Film"])

    # Mark with invalid status
    result = runner.invoke(app, [
        "watch", "1",
        "--status", "invalid_status"
    ])

    assert result.exit_code == 1
    assert "watch status" in result.stdout.lower()


def test_cli_watch_invalid_rating(setup_db):
    """Test movie watch command with invalid rating."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Add a film
    runner.invoke(app, ["add", "Test Film"])

    # Mark with invalid rating
    result = runner.invoke(app, [
        "watch", "1",
        "--rating", "15.0"
    ])

    assert result.exit_code == 1
    assert "rating" in result.stdout.lower()


def test_cli_stats(setup_db):
    """Test movie stats command."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Add films
    runner.invoke(app, ["add", "Film A", "--rating", "9.0"])
    runner.invoke(app, ["add", "Film B", "--rating", "8.0"])

    result = runner.invoke(app, ["stats"])

    assert result.exit_code == 0
    assert "Statistics" in result.stdout


def test_cli_multiple_films(setup_db):
    """Test adding and managing multiple films."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Add multiple films
    for i in range(3):
        runner.invoke(app, [
            "add", f"Multi Film {i}",
            "--imdb-id", f"tt999999{i}",
            "--rating", str(6 + i)
        ])

    # List all films
    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0
    assert "Total:" in result.stdout

    # Watch one film (just verify it works)
    result = runner.invoke(app, ["watch", "1", "--status", "watched", "--rating", "8.0"])
    assert result.exit_code == 0

    # Get stats (verify it runs without error)
    result = runner.invoke(app, ["stats"])
    assert result.exit_code == 0
    assert "Statistics" in result.stdout


def test_cli_process_no_external_drive(setup_db):
    """Test process command without external drive configured."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    result = runner.invoke(app, ["process"])

    assert result.exit_code == 1
    assert "not configured" in result.stdout.lower()


def test_cli_process_no_movies(setup_db):
    """Test process command with empty new movies directory."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Configure external drive
    external_drive = tmp_path / "external_drive"
    external_drive.mkdir()
    (external_drive / "films").mkdir()
    (external_drive / "new_movies").mkdir()

    runner.invoke(app, [
        "config", "set", "storage.external_drive_path", str(external_drive)
    ])

    # Try to process (should find no movies)
    result = runner.invoke(app, ["process", "--dry-run"])

    assert result.exit_code == 0
    assert "no movie files" in result.stdout.lower() or "found 0" in result.stdout.lower()


def test_cli_process_dry_run(setup_db):
    """Test process command in dry-run mode."""
    db, tmp_path = setup_db
    runner.invoke(app, ["init"])

    # Setup external drive with test movie
    external_drive = tmp_path / "external_drive"
    external_drive.mkdir()
    (external_drive / "films").mkdir()
    new_movies = external_drive / "new_movies"
    new_movies.mkdir()

    # Create test movie file
    (new_movies / "Test_Movie_2020.mkv").write_text("dummy")

    runner.invoke(app, [
        "config", "set", "storage.external_drive_path", str(external_drive)
    ])

    # Process with dry-run
    result = runner.invoke(app, ["process", "--dry-run", "--no-confirm"])

    # Debug output
    if result.exit_code != 0:
        print(f"Exit code: {result.exit_code}")
        print(f"Stdout: {result.stdout}")

    assert result.exit_code == 0

    # Verify file still exists (dry-run didn't move it)
    assert (new_movies / "Test_Movie_2020.mkv").exists()
