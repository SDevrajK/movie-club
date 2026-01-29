"""CLI interface for Movie Club."""

import typer
from typing import Optional
from pathlib import Path
from datetime import date
from rich.console import Console
from rich.table import Table
from .config import ConfigManager
from .database import FilmDatabase
from .models import FilmCreate
from .formatters import console, create_films_table, add_film_to_table, display_film_detail
from .validators import (
    validate_rating, validate_imdb_id, validate_date,
    validate_language_code, validate_country_code, validate_watch_status
)
from .importer import MovieImporter
from .snapshot import DirectorySnapshot
from .snapshot_importer import SnapshotImporter
from .cleanup import SnapshotCleaner

app = typer.Typer(
    name="movie",
    help="Personal film library management system",
    add_completion=False
)

# Global state
_db: Optional[FilmDatabase] = None
_config: Optional[ConfigManager] = None


def get_db() -> FilmDatabase:
    """Get database instance with lazy initialization."""
    global _db
    if _db is None:
        _config_mgr = get_config()
        _db = FilmDatabase(_config_mgr.config.database.path)
    return _db


def get_config() -> ConfigManager:
    """Get configuration manager with lazy initialization."""
    global _config
    if _config is None:
        _config = ConfigManager()
    return _config


def check_initialized() -> bool:
    """Check if database is initialized."""
    config_mgr = get_config()
    db_path = Path(config_mgr.config.database.path)
    return db_path.exists()


def ensure_initialized() -> None:
    """Ensure database is initialized, exit if not."""
    if not check_initialized():
        console.print("[red]Error:[/red] Database not initialized")
        console.print("Run 'movie init' to initialize the system")
        raise typer.Exit(code=1)


@app.command()
def init() -> None:
    """Initialize database and configuration."""
    config_mgr = get_config()
    db = get_db()

    # Initialize database
    db.init_db()

    # Save default configuration
    config_mgr.save_config()

    console.print("\n[bold green]✓[/bold green] Movie Club initialized!\n")

    console.print("[bold]Welcome to Movie Club![/bold]\n")
    console.print("Your personal film library management tool.\n")

    console.print("[bold]Getting Started:[/bold]")
    console.print("  1. Set external drive path: [cyan]movie config set storage.external_drive_path /path/to/drive[/cyan]")
    console.print("  2. Add your first film: [cyan]movie add \"Film Title\"[/cyan]")
    console.print("  3. List your collection: [cyan]movie list[/cyan]")
    console.print("  4. Get film details: [cyan]movie show <id>[/cyan]\n")


@app.command()
def config(
    action: str = typer.Argument("show", help="show, set, get"),
    key: Optional[str] = typer.Argument(None, help="Config key (dot notation)"),
    value: Optional[str] = typer.Argument(None, help="Value to set"),
) -> None:
    """Manage configuration."""
    config_mgr = get_config()

    if action == "show":
        config_dict = config_mgr.get_config_dict()
        table = Table(title="Configuration", show_header=True)
        table.add_column("Key", style="cyan")
        table.add_column("Value", style="magenta")

        def flatten_dict(d, prefix=""):
            for k, v in d.items():
                if isinstance(v, dict):
                    yield from flatten_dict(v, f"{prefix}{k}.")
                else:
                    yield (f"{prefix}{k}", str(v))

        for k, v in sorted(flatten_dict(config_dict)):
            table.add_row(k, v)

        console.print(table)

    elif action == "get":
        if not key:
            console.print("[red]Error:[/red] Key required for 'get' action")
            raise typer.Exit(code=1)
        try:
            value = config_mgr.get_config(key)
            console.print(f"[cyan]{key}[/cyan] = {value}")
        except AttributeError:
            console.print(f"[red]Error:[/red] Configuration key '{key}' not found")
            raise typer.Exit(code=1)

    elif action == "set":
        if not key or value is None:
            console.print("[red]Error:[/red] Key and value required for 'set' action")
            raise typer.Exit(code=1)
        try:
            config_mgr.update_config(key, value)
            console.print(f"[bold green]✓[/bold green] Configuration updated: {key} = {value}")
        except Exception as e:
            console.print(f"[red]Error:[/red] {e}")
            raise typer.Exit(code=1)

    else:
        console.print(f"[red]Error:[/red] Unknown action '{action}'")
        raise typer.Exit(code=1)


@app.command()
def add(
    title: str = typer.Argument(..., help="Film title"),
    imdb_id: Optional[str] = typer.Option(None, "--imdb-id", help="IMDb ID (tt...)"),
    tmdb_id: Optional[int] = typer.Option(None, "--tmdb-id", help="TMDb ID"),
    year: Optional[int] = typer.Option(None, "--year", help="Release year"),
    rating: Optional[float] = typer.Option(None, "--rating", help="Film rating (0-10)"),
    language: Optional[str] = typer.Option(None, "--language", help="Original language (ISO 639-1 code)"),
    countries: Optional[str] = typer.Option(None, "--countries", help="Countries (comma-separated codes)"),
    keywords: Optional[str] = typer.Option(None, "--keywords", help="Keywords/genres (comma-separated)"),
    plot: Optional[str] = typer.Option(None, "--plot", help="Plot summary"),
    file_path: Optional[str] = typer.Option(None, "--file", help="Film file path"),
) -> None:
    """Add a film to the library with optional metadata."""
    ensure_initialized()

    # Validate inputs
    if imdb_id:
        try:
            validate_imdb_id(imdb_id)
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")
            raise typer.Exit(code=1)

    if rating is not None:
        try:
            validate_rating(rating)
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")
            raise typer.Exit(code=1)

    if language:
        try:
            validate_language_code(language)
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")
            raise typer.Exit(code=1)

    # Get language ID if provided
    original_language_id = None
    db = get_db()
    if language:
        lang_names = {"en": "English", "fr": "French", "es": "Spanish", "de": "German",
                     "it": "Italian", "ja": "Japanese", "zh": "Chinese", "ru": "Russian",
                     "pt": "Portuguese", "ko": "Korean"}
        lang_name = lang_names.get(language, language.upper())
        original_language_id = db.get_or_create_language(language, lang_name)

    # Parse countries
    country_list = None
    if countries:
        country_codes = [c.strip().upper() for c in countries.split(",")]
        country_names = {"US": "United States", "FR": "France", "ES": "Spain", "DE": "Germany",
                        "IT": "Italy", "JP": "Japan", "CN": "China", "RU": "Russia",
                        "GB": "United Kingdom", "CA": "Canada"}
        country_list = []
        for code in country_codes:
            try:
                validate_country_code(code)
                name = country_names.get(code, code)
                country_list.append({"code": code, "name": name})
            except ValueError as e:
                console.print(f"[red]Error:[/red] {e}")
                raise typer.Exit(code=1)

    # Parse keywords
    keyword_list = None
    if keywords:
        keyword_list = [{"name": k.strip(), "type": "genre"} for k in keywords.split(",")]

    # Create film
    release_date = None
    if year:
        release_date = f"{year}-01-01"

    film = FilmCreate(
        title=title,
        imdb_id=imdb_id,
        tmdb_id=tmdb_id,
        original_language_id=original_language_id,
        release_date=release_date,
        rating=rating,
        plot_summary=plot,
        file_path=file_path,
    )

    try:
        film_id = db.add_film(film, countries=country_list, keywords=keyword_list)
        console.print(f"[bold green]✓[/bold green] Film added with ID: {film_id}")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def list(
    language: Optional[str] = typer.Option(None, "--language", help="Filter by language code"),
    country: Optional[str] = typer.Option(None, "--country", help="Filter by country code"),
    min_rating: Optional[float] = typer.Option(None, "--min-rating", help="Minimum rating"),
    max_rating: Optional[float] = typer.Option(None, "--max-rating", help="Maximum rating"),
    year_from: Optional[int] = typer.Option(None, "--year-from", help="Films from year onwards"),
    year_to: Optional[int] = typer.Option(None, "--year-to", help="Films up to year"),
    status: Optional[str] = typer.Option(None, "--status", help="Watch status filter"),
    keyword: Optional[str] = typer.Option(None, "--keyword", help="Filter by keyword"),
    sort_by: str = typer.Option("added_date", help="Sort by: title, year, rating, added_date, watch_date"),
    order: str = typer.Option("desc", help="Sort order: asc, desc"),
) -> None:
    """List films in library with advanced filtering and sorting."""
    ensure_initialized()

    db = get_db()
    config_mgr = get_config()

    # Build filters
    filters = {}
    if min_rating is not None:
        filters["min_rating"] = min_rating
    if status:
        filters["watch_status"] = status

    # Get all films (we'll do post-filtering for complex cases)
    films = db.get_all_films(filters)

    # Apply additional filters (max_rating, year range)
    if max_rating is not None:
        films = [f for f in films if f.rating is None or f.rating <= max_rating]

    if year_from is not None:
        films = [f for f in films if f.release_date is None or f.release_date.year >= year_from]

    if year_to is not None:
        films = [f for f in films if f.release_date is None or f.release_date.year <= year_to]

    if keyword:
        films = [f for f in films if any(k.name.lower() == keyword.lower() for k in f.keywords)]

    if language:
        films = [f for f in films if f.original_language_id is not None]  # Would need language name lookup

    if country:
        films = [f for f in films if any(c.code.upper() == country.upper() for c in f.countries)]

    if not films:
        console.print("[dim]No films found matching criteria[/dim]")
        return

    # Sort films
    reverse = order.lower() == "desc"
    if sort_by == "title":
        films.sort(key=lambda f: f.title, reverse=reverse)
    elif sort_by == "year":
        films.sort(key=lambda f: f.release_date.year if f.release_date else 0, reverse=reverse)
    elif sort_by == "rating":
        films.sort(key=lambda f: f.rating if f.rating is not None else 0, reverse=reverse)
    elif sort_by == "watch_date":
        films.sort(
            key=lambda f: f.user_data.watch_date if f.user_data and f.user_data.watch_date else "9999-12-31",
            reverse=reverse
        )
    else:  # added_date (default)
        films.sort(key=lambda f: f.added_date, reverse=reverse)

    table = create_films_table()

    for film in films:
        add_film_to_table(table, film)

    console.print(table)
    console.print(f"\n[dim]Total: {len(films)} films[/dim]")


@app.command()
def show(film_id: int = typer.Argument(..., help="Film ID")) -> None:
    """Show detailed film information."""
    ensure_initialized()

    db = get_db()
    film = db.get_film(film_id)

    if not film:
        console.print(f"[red]Error:[/red] Film with ID {film_id} not found")
        raise typer.Exit(code=1)

    display_film_detail(film)


@app.command()
def update(
    film_id: int = typer.Argument(..., help="Film ID"),
    title: Optional[str] = typer.Option(None, "--title", help="New title"),
    rating: Optional[float] = typer.Option(None, "--rating", help="New rating (0-10)"),
    plot: Optional[str] = typer.Option(None, "--plot", help="New plot summary"),
    keywords: Optional[str] = typer.Option(None, "--keywords", help="New keywords (comma-separated, replaces existing)"),
) -> None:
    """Update film metadata."""
    ensure_initialized()

    db = get_db()
    film = db.get_film(film_id)

    if not film:
        console.print(f"[red]Error:[/red] Film with ID {film_id} not found")
        raise typer.Exit(code=1)

    # Validate rating if provided
    if rating is not None:
        try:
            validate_rating(rating)
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")
            raise typer.Exit(code=1)

    # Update fields
    update_dict = {}
    if title is not None:
        update_dict["title"] = title
    if rating is not None:
        update_dict["rating"] = rating
    if plot is not None:
        update_dict["plot_summary"] = plot

    if update_dict:
        success = db.update_film(film_id, **update_dict)
        if not success:
            console.print("[red]Error:[/red] Could not update film")
            raise typer.Exit(code=1)

    # Handle keywords separately (M:M relationship)
    if keywords is not None:
        # Delete existing keywords for this film
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM film_keywords WHERE film_id = ?", (film_id,))
            conn.commit()

        # Add new keywords
        keyword_list = [k.strip() for k in keywords.split(",") if k.strip()]
        for keyword_name in keyword_list:
            keyword_id = db.get_or_create_keyword(keyword_name, "genre")
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT OR IGNORE INTO film_keywords (film_id, keyword_id) VALUES (?, ?)",
                    (film_id, keyword_id)
                )
                conn.commit()

    console.print(f"[bold green]✓[/bold green] Film {film_id} updated")


@app.command()
def watch(
    film_id: int = typer.Argument(..., help="Film ID"),
    status: str = typer.Option("watched", "--status", help="Watch status: watched, in_progress, wishlist, not_watched"),
    rating: Optional[float] = typer.Option(None, "--rating", help="Your rating (0-10)"),
    notes: Optional[str] = typer.Option(None, "--notes", help="Personal notes"),
) -> None:
    """Mark film as watched and add personal data."""
    ensure_initialized()

    db = get_db()
    film = db.get_film(film_id)

    if not film:
        console.print(f"[red]Error:[/red] Film with ID {film_id} not found")
        raise typer.Exit(code=1)

    # Validate status
    try:
        validate_watch_status(status)
    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)

    # Validate rating if provided
    if rating is not None:
        try:
            validate_rating(rating)
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")
            raise typer.Exit(code=1)

    # Update user data
    update_dict = {"watch_status": status}
    if rating is not None:
        update_dict["user_rating"] = rating
    if notes is not None:
        update_dict["personal_notes"] = notes
    if status == "watched":
        update_dict["watch_date"] = date.today()

    success = db.update_user_data(film_id, **update_dict)

    if success:
        console.print(f"[bold green]✓[/bold green] Film {film_id} marked as {status.replace('_', ' ')}")
    else:
        console.print("[red]Error:[/red] Could not update watch status")
        raise typer.Exit(code=1)


@app.command()
def stats() -> None:
    """Display library statistics."""
    ensure_initialized()

    db = get_db()
    films = db.get_all_films()

    if not films:
        console.print("No films in library")
        return

    table = Table(title="Library Statistics")
    table.add_column("Statistic", style="cyan")
    table.add_column("Value", style="magenta")

    table.add_row("Total Films", str(len(films)))

    # Count by watch status
    status_counts = {}
    for film in films:
        if film.user_data:
            status = film.user_data.watch_status.value
            status_counts[status] = status_counts.get(status, 0) + 1

    for status, count in sorted(status_counts.items()):
        table.add_row(f"  {status.replace('_', ' ').title()}", str(count))

    # Average rating
    ratings = [f.rating for f in films if f.rating is not None]
    if ratings:
        avg_rating = sum(ratings) / len(ratings)
        table.add_row("Average Rating", f"{avg_rating:.1f}/10")

    console.print(table)


@app.command()
def process(
    dry_run: bool = typer.Option(False, "--dry-run", help="Show what would be imported without moving files"),
    skip_confirm: bool = typer.Option(False, "--no-confirm", help="Skip confirmation prompts"),
) -> None:
    """Process new movies from the new movies directory.

    Scans the configured new movies directory, detects movie files, parses metadata,
    organizes files into the films directory, and updates the database.
    """
    ensure_initialized()

    config_mgr = get_config()
    external_drive = config_mgr.config.storage.external_drive_path

    if not external_drive:
        console.print("[red]Error:[/red] External drive path not configured")
        console.print("Set it with: [cyan]movie config set storage.external_drive_path /path/to/drive[/cyan]")
        raise typer.Exit(code=1)

    # Initialize importer
    db = get_db()
    importer = MovieImporter(
        db,
        external_drive,
        config_mgr.config.storage.new_movies_subdir
    )

    if not importer.new_movies_dir.exists():
        console.print(f"[yellow]New movies directory not found:[/yellow] {importer.new_movies_dir}")
        console.print("Create this directory and add movie files to get started.")
        raise typer.Exit(code=1)

    # Scan for movies
    movie_files = importer.scan_new_movies()

    if not movie_files:
        console.print("[yellow]No movie files found in new movies directory[/yellow]")
        raise typer.Exit(code=0)

    console.print(f"\n[bold]Found {len(movie_files)} movie file(s)[/bold]\n")

    # Show detected movies
    detected_table = Table(title="Detected Movies", show_header=True)
    detected_table.add_column("File", style="cyan")
    detected_table.add_column("Title", style="green")
    detected_table.add_column("Year", style="yellow")

    for movie_file in movie_files:
        title, year = importer.parse_filename(movie_file.name)
        detected_table.add_row(
            movie_file.name,
            title or "[red]<Failed to parse>[/red]",
            str(year) if year else "—"
        )

    console.print(detected_table)

    if dry_run:
        console.print("\n[yellow][DRY RUN][/yellow] No files will be moved\n")

    if not skip_confirm:
        console.print("\n[yellow]Review the detected movies above.[/yellow]")
        response = typer.confirm("Proceed with import?")
        if not response:
            console.print("[dim]Import cancelled[/dim]")
            raise typer.Exit(code=0)

    # Process movies
    console.print("\n[bold]Processing movies...[/bold]\n")

    results = importer.process_all(dry_run=dry_run)

    # Show results
    if results.get("error"):
        console.print(f"[red]Error:[/red] {results['error']}")
        raise typer.Exit(code=1)

    # Imported
    if results["imported"]:
        table = Table(title="Imported", show_header=True)
        table.add_column("Title", style="green")
        table.add_column("Year", style="cyan")
        table.add_column("ID", style="magenta")

        for item in results["imported"]:
            table.add_row(
                item["title"],
                str(item.get("year", "—")),
                str(item.get("film_id", "—"))
            )

        console.print(table)

    # Failed
    if results["failed"]:
        console.print("\n[red][bold]Failed[/bold][/red]")
        for item in results["failed"]:
            if isinstance(item, dict):
                console.print(f"  • {item.get('file', 'Unknown')}: {item.get('reason', 'Unknown error')}")
            else:
                console.print(f"  • {item}")

    # Summary
    console.print(f"\n[bold]Summary:[/bold]")
    console.print(f"  Imported: {len([x for x in results.get('imported', []) if 'film_id' in x])}")
    console.print(f"  Failed: {len(results.get('failed', []))}")

    if dry_run:
        console.print("\n[yellow]This was a dry-run. Run without --dry-run to actually import.[/yellow]")


@app.command()
def snapshot(
    source_path: str = typer.Argument(..., help="Path to directory to snapshot"),
    output: Optional[str] = typer.Option(
        "data/drive_snapshot.json",
        "--output", "-o",
        help="Output file path for snapshot"
    ),
    show_summary: bool = typer.Option(
        True,
        "--summary/--no-summary",
        help="Display summary after snapshot"
    )
) -> None:
    """Create a snapshot of a directory structure.

    This tool scans a directory (like an external drive) and saves a JSON manifest
    that can be analyzed without direct filesystem access.

    Example:
        movie snapshot "E:\\Videos\\MovieLibrary" --output data/snapshot.json
    """
    if not check_initialized():
        console.print("[red]Error:[/red] Database not initialized. Run 'movie init' first.")
        raise typer.Exit(code=1)

    try:
        console.print(f"[bold]Scanning directory:[/bold] {source_path}")
        snap = DirectorySnapshot(source_path)
        snap.scan()

        output_path = snap.save(output)
        console.print(f"[green]✓ Snapshot saved to:[/green] {output_path}")

        if show_summary:
            console.print("\n" + snap.summarize())

    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def analyze_snapshot(
    snapshot_file: str = typer.Option(
        "data/drive_snapshot.json",
        "--snapshot", "-s",
        help="Path to snapshot JSON file"
    ),
    actual_path: Optional[str] = typer.Option(
        None,
        "--path",
        help="Actual filesystem path to the scanned directory"
    )
) -> None:
    """Analyze a directory snapshot and show what can be imported.

    Example:
        movie analyze-snapshot --snapshot data/snapshot.json --path /actual/path
    """
    if not check_initialized():
        console.print("[red]Error:[/red] Database not initialized. Run 'movie init' first.")
        raise typer.Exit(code=1)

    try:
        snapshot_path = Path(snapshot_file)
        if not snapshot_path.exists():
            console.print(f"[red]Error:[/red] Snapshot file not found: {snapshot_file}")
            raise typer.Exit(code=1)

        if not actual_path:
            # Try to read from snapshot
            snap_data = DirectorySnapshot.load(str(snapshot_path))
            actual_path = snap_data.get("root_path")
            if not actual_path:
                console.print("[red]Error:[/red] Could not determine actual path. Use --path option.")
                raise typer.Exit(code=1)

        db = get_db()
        importer = SnapshotImporter(db, str(snapshot_path), actual_path)

        # Show analysis
        analysis = importer.analyze()
        console.print(f"[bold]Snapshot Analysis[/bold]")
        console.print(f"  Movies found: {len(analysis['movies_found'])}")
        console.print(f"  Subtitles: {len(analysis['subtitles'])}")
        console.print(f"  Posters: {len(analysis['posters'])}")

        # Show import plan
        importer.print_plan()

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def import_snapshot(
    snapshot_file: str = typer.Option(
        "data/drive_snapshot.json",
        "--snapshot", "-s",
        help="Path to snapshot JSON file"
    ),
    actual_path: Optional[str] = typer.Option(
        None,
        "--path",
        help="Actual filesystem path to the scanned directory"
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Preview imports without actually moving files"
    ),
    skip_confirm: bool = typer.Option(
        False,
        "--no-confirm",
        help="Skip confirmation prompt"
    )
) -> None:
    """Import movies from a directory snapshot.

    Example:
        movie import-snapshot --snapshot data/snapshot.json --path /actual/path
    """
    if not check_initialized():
        console.print("[red]Error:[/red] Database not initialized. Run 'movie init' first.")
        raise typer.Exit(code=1)

    try:
        snapshot_path = Path(snapshot_file)
        if not snapshot_path.exists():
            console.print(f"[red]Error:[/red] Snapshot file not found: {snapshot_file}")
            raise typer.Exit(code=1)

        if not actual_path:
            snap_data = DirectorySnapshot.load(str(snapshot_path))
            actual_path = snap_data.get("root_path")
            if not actual_path:
                console.print("[red]Error:[/red] Could not determine actual path. Use --path option.")
                raise typer.Exit(code=1)

        db = get_db()
        importer = SnapshotImporter(db, str(snapshot_path), actual_path)

        # Get import plan
        plan = importer.get_import_plan()
        if not plan:
            console.print("[yellow]No movies found in snapshot[/yellow]")
            raise typer.Exit(code=0)

        # Show what will be imported
        console.print(f"[bold]Import Plan ({len(plan)} movies):[/bold]\n")
        table = Table(show_header=True)
        table.add_column("Title", style="cyan")
        table.add_column("Year", style="magenta")
        table.add_column("Subtitles", style="green")
        table.add_column("Poster", style="yellow")

        for action in plan:
            title = action["title"] or "Unknown"
            year = str(action["year"]) if action["year"] else "—"
            subs = str(len(action["subtitles"]))
            poster = "✓" if action["poster"] else "—"
            table.add_row(title, year, subs, poster)

        console.print(table)

        # Ask for confirmation
        if not skip_confirm:
            if not typer.confirm(f"\nImport {len(plan)} movie(s)?"):
                console.print("[yellow]Cancelled[/yellow]")
                raise typer.Exit(code=0)

        # Import
        if dry_run:
            console.print("\n[yellow][bold]Dry-Run Mode[/bold][/yellow]\n")

        results = importer.import_from_plan(plan, dry_run=dry_run, metadata_only=True)

        # Show results
        if results["imported"]:
            imported_table = Table(title="Imported" if not dry_run else "Would Import", show_header=True)
            imported_table.add_column("Title", style="green")
            imported_table.add_column("Year", style="cyan")
            imported_table.add_column("ID", style="magenta")

            for item in results["imported"]:
                imported_table.add_row(
                    item["title"],
                    str(item.get("year", "—")),
                    str(item.get("film_id", "—"))
                )

            console.print(imported_table)

        if results["failed"]:
            console.print("\n[red][bold]Failed[/bold][/red]")
            for item in results["failed"]:
                console.print(f"  • {item.get('title', 'Unknown')}: {item.get('reason', 'Unknown error')}")

        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"  Imported: {len(results['imported'])}")
        console.print(f"  Failed: {len(results['failed'])}")

        if dry_run:
            console.print("\n[yellow]This was a dry-run. Run without --dry-run to actually import.[/yellow]")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def cleanup_snapshot(
    snapshot_file: str = typer.Option(
        "data/drive_snapshot.json",
        "--snapshot", "-s",
        help="Path to snapshot JSON file"
    ),
    apply: bool = typer.Option(
        False,
        "--apply",
        help="Apply cleanup and save cleaned snapshot"
    ),
    output: Optional[str] = typer.Option(
        None,
        "--output", "-o",
        help="Output file for cleaned snapshot (default: adds _cleaned suffix)"
    )
) -> None:
    """Analyze snapshot and identify files to remove.

    Shows a report of trailers, YouTube downloads, and tech-spec files
    that can be excluded from import.

    Example:
        movie cleanup-snapshot --snapshot data/drive_snapshot.json
        movie cleanup-snapshot --snapshot data/drive_snapshot.json --apply
    """
    try:
        snapshot_path = Path(snapshot_file)
        if not snapshot_path.exists():
            console.print(f"[red]Error:[/red] Snapshot file not found: {snapshot_file}")
            raise typer.Exit(code=1)

        # Load and analyze snapshot
        snapshot_data = DirectorySnapshot.load(str(snapshot_path))
        cleaner = SnapshotCleaner(snapshot_data)

        # Show report
        console.print(cleaner.get_cleanup_report())

        # Apply if requested
        if apply:
            cleaned_snapshot = cleaner.get_filtered_snapshot()

            # Determine output path
            if not output:
                snapshot_stem = snapshot_path.stem
                snapshot_suffix = snapshot_path.suffix
                output = str(snapshot_path.parent / f"{snapshot_stem}_cleaned{snapshot_suffix}")

            # Save cleaned snapshot
            output_path = Path(output)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, "w") as f:
                import json

                json.dump(cleaned_snapshot, f, indent=2)

            console.print(f"\n[green]✓ Cleaned snapshot saved:[/green] {output_path}")
            console.print(
                f"[cyan]Use this for import:[/cyan] movie import-snapshot --snapshot {output}"
            )

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def scan_storage(
    storage_path: str = typer.Option(
        "/mnt/films",
        "--storage", "-s",
        help="Path to network storage root (e.g., /mnt/films)"
    )
) -> None:
    """Scan network storage and analyze directory structure.

    Shows what needs to be renamed before import.

    Example:
        movie scan-storage --storage /mnt/films
    """
    try:
        from .storage_scanner import StorageScanner

        storage_root = Path(storage_path)
        if not storage_root.exists():
            console.print(f"[red]Error:[/red] Storage path not found: {storage_path}")
            raise typer.Exit(code=1)

        console.print(f"[cyan]Scanning storage: {storage_path}[/cyan]")
        scanner = StorageScanner(str(storage_root))

        # Print summary
        console.print(scanner.get_summary())

        # Get renaming plan
        plan = scanner.get_renaming_plan()
        if plan:
            console.print(f"\n[yellow]To prepare for import:[/yellow]")
            console.print(f"Run: [cyan]movie rename-storage --storage {storage_path} --plan[/cyan]")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def rename_storage(
    storage_path: str = typer.Option(
        "/mnt/films",
        "--storage", "-s",
        help="Path to network storage root (e.g., /mnt/films)"
    ),
    plan: bool = typer.Option(
        False,
        "--plan",
        help="Show what would be renamed without making changes"
    )
) -> None:
    """Rename directories on network storage to standard format.

    Renames film directories to follow pattern: "Title (Year)" or "Title"

    Example:
        movie rename-storage --storage /mnt/films --plan
        movie rename-storage --storage /mnt/films
    """
    try:
        from .storage_scanner import StorageScanner

        storage_root = Path(storage_path)
        if not storage_root.exists():
            console.print(f"[red]Error:[/red] Storage path not found: {storage_path}")
            raise typer.Exit(code=1)

        scanner = StorageScanner(str(storage_root))
        rename_plan = scanner.get_renaming_plan()

        if not rename_plan:
            console.print("[green]✓ All directories are properly named[/green]")
            raise typer.Exit(code=0)

        # Show plan
        console.print(f"\n[cyan]Renaming Plan ({len(rename_plan)} directories)[/cyan]")
        console.print("-" * 80)

        for i, rename_op in enumerate(rename_plan, 1):
            console.print(f"\n{i}. {rename_op['old_name']}")
            console.print(f"   Path: {rename_op['old_path']}")
            console.print(f"   → {rename_op['new_name']}")
            console.print(f"   ({rename_op['reason']})")

        console.print()

        if plan:
            console.print("[yellow]This is a plan view. Run without --plan to execute renaming.[/yellow]")
            raise typer.Exit(code=0)

        # Ask for confirmation
        if not typer.confirm(f"\nRename {len(rename_plan)} directories?"):
            console.print("[yellow]Rename cancelled[/yellow]")
            raise typer.Exit(code=0)

        # Execute renaming
        console.print("\n[cyan]Renaming directories...[/cyan]")
        failed = 0

        for rename_op in rename_plan:
            old_path = storage_root / rename_op["old_path"]
            new_path = old_path.parent / rename_op["new_name"]

            try:
                old_path.rename(new_path)
                console.print(f"  ✓ {rename_op['old_name']} → {rename_op['new_name']}")
            except Exception as e:
                console.print(f"  ✗ {rename_op['old_name']}: {str(e)}")
                failed += 1

        console.print(f"\n[green]✓ Renaming complete[/green]")
        console.print(f"  Renamed: {len(rename_plan) - failed} directories")
        if failed:
            console.print(f"  Failed: {failed} directories")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def prepare_files(
    storage_path: str = typer.Option(
        "/mnt/films",
        "--storage", "-s",
        help="Path to network storage root (e.g., /mnt/films)"
    ),
    plan: bool = typer.Option(
        False,
        "--plan",
        help="Show renaming plan without applying changes"
    )
) -> None:
    """Prepare video files by standardizing names.

    Renames video files to include title, year, and part number.
    Detects multipart films (cd1, cd2) and resolution variants (1080p, 720p).

    Example:
        movie prepare-files --storage /mnt/films --plan
        movie prepare-files --storage /mnt/films
    """
    try:
        from .file_renamer import FileRenamer

        storage_root = Path(storage_path)
        if not storage_root.exists():
            console.print(f"[red]Error:[/red] Storage path not found: {storage_path}")
            raise typer.Exit(code=1)

        console.print(f"[cyan]Scanning files in: {storage_path}[/cyan]\n")
        renamer = FileRenamer(str(storage_root))

        # Get plan
        rename_plan = renamer.get_renaming_plan()

        if not rename_plan:
            console.print("[green]✓ All video files are properly named[/green]")
            raise typer.Exit(code=0)

        # Print plan
        total_files = sum(len(p["rename_plan"]) for p in rename_plan)
        console.print(f"[yellow]{len(rename_plan)} directories need file renaming[/yellow]")
        console.print(f"[yellow]{total_files} files will be renamed[/yellow]\n")

        # Show first few examples
        console.print("[cyan]Examples:[/cyan]")
        count = 0
        for dir_plan in rename_plan[:3]:
            year_str = f" ({dir_plan['year']})" if dir_plan["year"] else ""
            console.print(f"\n{dir_plan['title']}{year_str}")
            for rename_op in dir_plan["rename_plan"][:3]:
                console.print(f"  {rename_op['old_name']}")
                console.print(f"  → {rename_op['new_name']}")
                count += 1

        if total_files > count:
            console.print(f"\n... and {total_files - count} more files")

        console.print()

        if plan:
            console.print("[yellow]Run without --plan to apply renaming[/yellow]")
            raise typer.Exit(code=0)

        # Ask for confirmation
        if not typer.confirm(f"Rename {total_files} files?"):
            console.print("[yellow]Cancelled[/yellow]")
            raise typer.Exit(code=0)

        # Apply renaming
        console.print("\n[cyan]Renaming files...[/cyan]")
        results = renamer.apply_renames(rename_plan)

        console.print(f"\n[green]✓ Complete[/green]")
        console.print(f"  Renamed: {results['success']} files")
        if results["failed"]:
            console.print(f"  [red]Failed: {results['failed']} files[/red]")
            if results["errors"]:
                console.print("\n[red]Errors:[/red]")
                for error in results["errors"][:5]:
                    console.print(f"  - {error}")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def import_network(
    storage_path: str = typer.Option(
        "/mnt/films",
        "--storage", "-s",
        help="Path to network storage root (e.g., /mnt/films)"
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show what would be imported without making changes"
    )
) -> None:
    """Import films from network storage (directory-based).

    One directory = one film. Automatically detects:
    - Multipart files (cd1, cd2, disc1, etc.)
    - Resolution variants (1080p, 720p)
    - Associated subtitles and posters

    Example:
        movie import-network --storage /mnt/films --dry-run
        movie import-network --storage /mnt/films
    """
    try:
        from .network_importer import NetworkImporter

        ensure_initialized()
        db = get_db()

        storage_root = Path(storage_path)
        if not storage_root.exists():
            console.print(f"[red]Error:[/red] Storage path not found: {storage_path}")
            raise typer.Exit(code=1)

        # Create importer and generate plan
        importer = NetworkImporter(db, str(storage_root))

        console.print(f"[cyan]Scanning storage: {storage_path}[/cyan]")
        plan = importer.get_import_plan()

        # Print plan
        importer.print_plan(plan)

        if not plan:
            console.print("[yellow]No films found to import[/yellow]")
            raise typer.Exit(code=0)

        # Show summary
        console.print(f"[cyan]Total films to import:[/cyan] {len(plan)}")
        console.print()

        if dry_run:
            console.print("[yellow]This is a dry-run. No changes made.[/yellow]")
            console.print("Run without --dry-run to actually import.")
            raise typer.Exit(code=0)

        # Ask for confirmation
        if not typer.confirm("Proceed with import?"):
            console.print("[yellow]Import cancelled[/yellow]")
            raise typer.Exit(code=0)

        # Execute import
        console.print("\n[cyan]Importing films...[/cyan]")
        results = importer.import_from_plan(plan)

        # Show results
        console.print(f"\n[green]✓ Import complete[/green]")
        console.print(f"  Imported: {len(results['imported'])} films")
        console.print(f"  Failed: {len(results['failed'])} films")

        if results["failed"]:
            console.print("\n[yellow]Failed imports:[/yellow]")
            for failure in results["failed"][:10]:
                console.print(f"  - {failure.get('title', failure.get('directory'))}: {failure['reason']}")

            if len(results["failed"]) > 10:
                console.print(f"  ... and {len(results['failed']) - 10} more")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


def main() -> None:
    """Entry point for CLI."""
    app()


if __name__ == "__main__":
    main()
