"""Display formatters for Movie Club."""

from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.style import Style
from .models import Film


console = Console()


def get_rating_style(rating: Optional[float]) -> str:
    """Get style for rating based on value.

    Args:
        rating: Rating value (0-10)

    Returns:
        Rich style name
    """
    if rating is None:
        return "dim"
    if rating >= 8:
        return "bold green"
    if rating >= 6:
        return "bold yellow"
    return "bold red"


def format_rating(rating: Optional[float]) -> Text:
    """Format rating as styled text.

    Args:
        rating: Rating value (0-10)

    Returns:
        Styled Text object
    """
    if rating is None:
        return Text("—", style="dim")
    return Text(f"{rating:.1f}", style=get_rating_style(rating))


def create_films_table(title: str = "Films", max_width: int = 140) -> Table:
    """Create base films table.

    Args:
        title: Table title
        max_width: Maximum table width (unused, kept for API compatibility)

    Returns:
        Rich Table object
    """
    table = Table(
        title=title,
        show_header=True,
        header_style="bold cyan",
        padding=(0, 1)
    )
    table.add_column("ID", style="dim", width=4)
    table.add_column("Title", width=50)
    table.add_column("Year", width=6)
    table.add_column("Language", width=10)
    table.add_column("Rating", width=8, justify="right")
    table.add_column("Status", width=12)

    return table


def add_film_to_table(table: Table, film: Film, user_language: str = "en") -> None:
    """Add film row to table.

    Args:
        table: Rich Table to add to
        film: Film model
        user_language: Language code for display (unused for now)
    """
    year = str(film.release_date.year) if film.release_date else "—"
    language = "—"
    status = "—"

    if film.user_data:
        status = film.user_data.watch_status.value.replace("_", " ").title()

    table.add_row(
        str(film.id),
        film.title[:50],
        year,
        language,
        format_rating(film.rating),
        status
    )


def display_film_detail(film: Film) -> None:
    """Display detailed film information.

    Args:
        film: Film model to display
    """
    # Build info text
    info_lines = [
        f"[bold]Title:[/bold] {film.title}",
        f"[bold]ID:[/bold] {film.id}",
    ]

    if film.release_date:
        info_lines.append(f"[bold]Release Date:[/bold] {film.release_date}")

    if film.imdb_id:
        info_lines.append(f"[bold]IMDb ID:[/bold] {film.imdb_id}")

    if film.tmdb_id:
        info_lines.append(f"[bold]TMDb ID:[/bold] {film.tmdb_id}")

    if film.rating is not None:
        rating_text = f"{film.rating:.1f}/10"
        info_lines.append(f"[bold]Rating:[/bold] {rating_text}")

    if film.countries:
        countries_text = ", ".join([c.name for c in film.countries])
        info_lines.append(f"[bold]Countries:[/bold] {countries_text}")

    if film.keywords:
        keywords_text = ", ".join([k.name for k in film.keywords])
        info_lines.append(f"[bold]Keywords:[/bold] {keywords_text}")

    if film.file_path:
        info_lines.append(f"[bold]File:[/bold] {film.file_path}")

    if film.plot_summary:
        info_lines.append(f"[bold]Plot:[/bold] {film.plot_summary}")

    if film.user_data:
        info_lines.append(f"[bold]Watch Status:[/bold] {film.user_data.watch_status.value.replace('_', ' ').title()}")
        if film.user_data.user_rating is not None:
            info_lines.append(f"[bold]Your Rating:[/bold] {film.user_data.user_rating:.1f}/10")
        if film.user_data.personal_notes:
            info_lines.append(f"[bold]Notes:[/bold] {film.user_data.personal_notes}")

    panel = Panel(
        "\n".join(info_lines),
        title=film.title,
        expand=False
    )
    console.print(panel)
