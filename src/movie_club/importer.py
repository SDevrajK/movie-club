"""Movie file importer for batch processing new movies."""

import re
import shutil
from pathlib import Path
from typing import Optional, List, Dict, Tuple
from .models import FilmCreate
from .database import FilmDatabase


class MovieImporter:
    """Import and organize movie files from a new movies directory."""

    # Common movie file extensions
    MOVIE_EXTENSIONS = {".mkv", ".mp4", ".avi", ".mov", ".flv", ".wmv", ".webm"}
    # Subtitle extensions
    SUBTITLE_EXTENSIONS = {".srt", ".ass", ".ssa", ".sub", ".vtt"}
    # Poster extensions
    POSTER_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".gif"}

    def __init__(self, db: FilmDatabase, external_drive_path: str, new_movies_subdir: str = "new_movies"):
        """Initialize importer.

        Args:
            db: FilmDatabase instance
            external_drive_path: Path to external drive
            new_movies_subdir: Subdirectory name for new movies
        """
        self.db = db
        self.external_drive_path = Path(external_drive_path)
        self.new_movies_dir = self.external_drive_path / new_movies_subdir
        self.films_dir = self.external_drive_path / "films"

    def scan_new_movies(self) -> List[Path]:
        """Scan new movies directory for movie files.

        Returns:
            List of movie file paths
        """
        if not self.new_movies_dir.exists():
            return []

        movie_files = []
        for file_path in self.new_movies_dir.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in self.MOVIE_EXTENSIONS:
                movie_files.append(file_path)

        return sorted(movie_files)

    def parse_filename(self, filename: str) -> Optional[Tuple[str, Optional[int]]]:
        """Parse filename to extract title and year.

        Supports formats:
        - "Movie Title (Year).mkv"
        - "Movie Title_Year.mkv"
        - "Movie_Title_Year.mkv"
        - "Movie Title Year.mkv"

        Args:
            filename: Filename without path

        Returns:
            Tuple of (title, year) or None if parsing fails
        """
        # Remove extension
        name = Path(filename).stem

        # Try parsing with parentheses: "Title (Year)"
        match = re.match(r"^(.+?)\s*\((\d{4})\)$", name)
        if match:
            title = match.group(1).strip()
            year = int(match.group(2))
            return (title, year)

        # Try parsing with underscore or space before year: "Title_Year" or "Title Year"
        match = re.match(r"^(.+?)[\s_]+(\d{4})$", name)
        if match:
            title = match.group(1).strip().replace("_", " ")
            year = int(match.group(2))
            return (title, year)

        # If no year found, return title only
        title = name.replace("_", " ").replace("  ", " ").strip()
        return (title, None)

    def collect_associated_files(self, movie_file: Path) -> Dict[str, List[Path]]:
        """Collect all associated files for a movie.

        Args:
            movie_file: Path to movie file

        Returns:
            Dict with keys: 'movie', 'subtitles', 'posters'
        """
        stem = movie_file.stem
        associated = {
            "movie": [movie_file],
            "subtitles": [],
            "posters": []
        }

        # Look for related files in same directory
        for file_path in self.new_movies_dir.iterdir():
            if not file_path.is_file():
                continue

            file_stem = file_path.stem

            # Check if this file is related to the movie
            if not (file_stem == stem or file_stem.startswith(stem)):
                continue

            # Skip the main movie file
            if file_path == movie_file:
                continue

            # Categorize by extension
            if file_path.suffix.lower() in self.SUBTITLE_EXTENSIONS:
                associated["subtitles"].append(file_path)
            elif file_path.suffix.lower() in self.POSTER_EXTENSIONS:
                associated["posters"].append(file_path)

        return associated

    def create_film_directory(self, title: str, year: Optional[int]) -> Path:
        """Create directory for film.

        Args:
            title: Film title
            year: Release year (optional)

        Returns:
            Path to created directory
        """
        # Create folder name: "Title_Year" or just "Title"
        if year:
            folder_name = f"{title}_{year}".replace(" ", "_")
        else:
            folder_name = title.replace(" ", "_")

        film_path = self.films_dir / folder_name
        film_path.mkdir(parents=True, exist_ok=True)

        return film_path

    def move_movie_file(self, source: Path, dest_dir: Path, title: str, year: Optional[int]) -> Path:
        """Move movie file to destination with standardized naming.

        Args:
            source: Source file path
            dest_dir: Destination directory
            title: Film title
            year: Release year

        Returns:
            Path to moved file
        """
        # Create standardized filename
        if year:
            new_name = f"{title}_{year}{source.suffix}".replace(" ", "_")
        else:
            new_name = f"{title}{source.suffix}".replace(" ", "_")

        dest_path = dest_dir / new_name
        shutil.move(str(source), str(dest_path))

        return dest_path

    def move_subtitle_files(self, subtitles: List[Path], dest_dir: Path, title: str, year: Optional[int]) -> List[Path]:
        """Move subtitle files to destination.

        Args:
            subtitles: List of subtitle file paths
            dest_dir: Destination directory
            title: Film title
            year: Release year

        Returns:
            List of moved subtitle paths
        """
        moved = []
        for subtitle in subtitles:
            # Try to extract language code from filename
            # Format: "Movie.en.srt" or "Movie [en].srt" or "Movie_en.srt"
            lang_match = re.search(r"[._\-\[]([a-z]{2})[.\]_]", subtitle.name.lower())
            lang_code = lang_match.group(1) if lang_match else "en"

            if year:
                new_name = f"{title}_{year}.{lang_code}{subtitle.suffix}".replace(" ", "_")
            else:
                new_name = f"{title}.{lang_code}{subtitle.suffix}".replace(" ", "_")

            dest_path = dest_dir / new_name
            shutil.move(str(subtitle), str(dest_path))
            moved.append(dest_path)

        return moved

    def move_poster_file(self, poster: Path, dest_dir: Path) -> Path:
        """Move poster file to destination with standardized naming.

        Args:
            poster: Poster file path
            dest_dir: Destination directory

        Returns:
            Path to moved file
        """
        # Use standard poster naming
        new_name = f"poster{poster.suffix}"
        dest_path = dest_dir / new_name
        shutil.move(str(poster), str(dest_path))

        return dest_path

    def import_movie(
        self,
        movie_file: Path,
        imdb_id: Optional[str] = None,
        confirm: bool = True
    ) -> Optional[int]:
        """Import a single movie and organize its files.

        Args:
            movie_file: Path to movie file
            imdb_id: Optional IMDb ID
            confirm: If True, return film ID; if False, return None (for dry-run)

        Returns:
            Film ID if imported, None if cancelled or failed
        """
        # Parse filename
        title, year = self.parse_filename(movie_file.name)
        if not title:
            return None

        # Collect associated files
        associated = self.collect_associated_files(movie_file)

        # Create film directory
        film_dir = self.create_film_directory(title, year)

        # Move movie file
        movie_path = self.move_movie_file(movie_file, film_dir, title, year)

        # Move subtitles
        subtitle_paths = self.move_subtitle_files(associated["subtitles"], film_dir, title, year)

        # Move poster (use first one if multiple)
        poster_path = None
        if associated["posters"]:
            poster_path = self.move_poster_file(associated["posters"][0], film_dir)

        # Create database entry
        film_create = FilmCreate(
            title=title,
            imdb_id=imdb_id,
            release_date=f"{year}-01-01" if year else None,
            file_path=str(movie_path.relative_to(self.external_drive_path)),
            poster_path=str(poster_path.relative_to(self.external_drive_path)) if poster_path else None
        )

        try:
            film_id = self.db.add_film(film_create)
            return film_id
        except Exception as e:
            # Rollback: move files back on database error
            shutil.rmtree(film_dir)
            raise Exception(f"Failed to create database entry: {e}")

    def process_all(self, dry_run: bool = False) -> Dict[str, any]:
        """Process all movies in new movies directory.

        Args:
            dry_run: If True, only detect movies without moving files

        Returns:
            Dict with results: {'imported': [...], 'failed': [...], 'skipped': [...]}
        """
        if not self.external_drive_path.exists():
            return {"error": f"External drive path not found: {self.external_drive_path}"}

        if not self.new_movies_dir.exists():
            return {"error": f"New movies directory not found: {self.new_movies_dir}"}

        results = {
            "imported": [],
            "failed": [],
            "skipped": []
        }

        movie_files = self.scan_new_movies()

        if not movie_files:
            results["skipped"].append("No movie files found in new movies directory")
            return results

        for movie_file in movie_files:
            try:
                title, year = self.parse_filename(movie_file.name)

                if not title:
                    results["failed"].append({
                        "file": movie_file.name,
                        "reason": "Could not parse filename"
                    })
                    continue

                if dry_run:
                    results["imported"].append({
                        "file": movie_file.name,
                        "title": title,
                        "year": year,
                        "status": "Would be imported (dry-run)"
                    })
                else:
                    film_id = self.import_movie(movie_file)
                    if film_id:
                        results["imported"].append({
                            "file": movie_file.name,
                            "title": title,
                            "year": year,
                            "film_id": film_id,
                            "status": "Imported"
                        })
                    else:
                        results["failed"].append({
                            "file": movie_file.name,
                            "reason": "Database import failed"
                        })

            except Exception as e:
                results["failed"].append({
                    "file": movie_file.name,
                    "reason": str(e)
                })

        return results
