"""Import movies from directory snapshots."""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from .snapshot import DirectorySnapshot
from .importer import MovieImporter
from .database import FilmDatabase
from .models import FilmCreate


class SnapshotImporter:
    """Import movies from a directory snapshot without direct filesystem access."""

    def __init__(self, db: FilmDatabase, snapshot_path: str, root_path: str):
        """Initialize snapshot importer.

        Args:
            db: FilmDatabase instance
            snapshot_path: Path to snapshot JSON file
            root_path: Actual filesystem path to the directory being snapshotted
                      (needed for actual file operations)
        """
        self.db = db
        self.snapshot_path = Path(snapshot_path)
        self.root_path = Path(root_path)
        self.snapshot_data = DirectorySnapshot.load(str(snapshot_path))
        self.importer = MovieImporter(db, str(self.root_path))

    def analyze(self) -> Dict[str, Any]:
        """Analyze snapshot for movies to import.

        Returns:
            Dictionary with analysis results
        """
        analysis = {
            "total_files": len(self.snapshot_data["files"]),
            "movies_found": [],
            "subtitles": [],
            "posters": [],
            "other_files": []
        }

        movie_extensions = {".mkv", ".mp4", ".avi", ".mov", ".flv", ".wmv", ".webm"}
        subtitle_extensions = {".srt", ".ass", ".ssa", ".sub", ".vtt"}
        poster_extensions = {".jpg", ".jpeg", ".png", ".bmp", ".gif"}

        for file_entry in self.snapshot_data["files"]:
            ext = file_entry["extension"].lower()
            path = file_entry["path"]

            if ext in movie_extensions:
                # Try to parse the filename to get title and year
                filename = file_entry["filename"]
                title, year = self.importer.parse_filename(filename)
                analysis["movies_found"].append({
                    "path": path,
                    "filename": filename,
                    "title": title,
                    "year": year
                })
            elif ext in subtitle_extensions:
                analysis["subtitles"].append({
                    "path": path,
                    "filename": file_entry["filename"]
                })
            elif ext in poster_extensions:
                analysis["posters"].append({
                    "path": path,
                    "filename": file_entry["filename"]
                })
            else:
                analysis["other_files"].append({
                    "path": path,
                    "filename": file_entry["filename"],
                    "extension": ext
                })

        return analysis

    def get_import_plan(self) -> List[Dict[str, Any]]:
        """Generate a plan for importing movies.

        Returns:
            List of import actions to perform
        """
        analysis = self.analyze()
        plan = []

        for movie in analysis["movies_found"]:
            action = {
                "type": "import_movie",
                "movie_file": movie["path"],
                "title": movie["title"],
                "year": movie["year"],
                "subtitles": [],
                "poster": None
            }

            # Find associated subtitles
            movie_stem = Path(movie["filename"]).stem
            for subtitle in analysis["subtitles"]:
                subtitle_stem = Path(subtitle["filename"]).stem
                if subtitle_stem.startswith(movie_stem):
                    action["subtitles"].append(subtitle["path"])

            # Find associated poster
            for poster in analysis["posters"]:
                poster_stem = Path(poster["filename"]).stem
                if poster_stem.startswith(movie_stem) or poster["filename"] == "poster.jpg":
                    action["poster"] = poster["path"]
                    break

            plan.append(action)

        return plan

    def print_plan(self) -> None:
        """Print the import plan in human-readable format."""
        plan = self.get_import_plan()

        if not plan:
            print("No movies found in snapshot")
            return

        print(f"\nImport Plan ({len(plan)} movies):\n")

        for i, action in enumerate(plan, 1):
            title = action["title"] or action["movie_file"]
            year = f" ({action['year']})" if action["year"] else ""
            print(f"{i}. {title}{year}")
            print(f"   File: {action['movie_file']}")

            if action["subtitles"]:
                print(f"   Subtitles: {len(action['subtitles'])} file(s)")
                for sub in action["subtitles"]:
                    print(f"     - {sub}")

            if action["poster"]:
                print(f"   Poster: {action['poster']}")

            print()

    def import_from_plan(self, plan: List[Dict[str, Any]], dry_run: bool = False, metadata_only: bool = True) -> Dict[str, Any]:
        """Import movies according to a plan.

        Args:
            plan: Import plan from get_import_plan()
            dry_run: If True, only simulate the import
            metadata_only: If True, only record metadata without moving files

        Returns:
            Results dictionary with imported and failed lists
        """
        results = {
            "imported": [],
            "failed": [],
            "dry_run": dry_run,
            "metadata_only": metadata_only
        }

        for action in plan:
            try:
                title = action.get("title")
                year = action.get("year")

                # Skip if no title parsed
                if not title:
                    results["failed"].append({
                        "title": "Unknown",
                        "reason": "Could not parse title from filename"
                    })
                    continue

                if dry_run:
                    results["imported"].append({
                        "title": title,
                        "year": year,
                        "status": "would_import",
                        "path": action["movie_file"]
                    })
                else:
                    # For snapshot imports, add metadata without moving files
                    if metadata_only:
                        film_id = self._import_metadata_only(
                            title=title,
                            year=year,
                            file_path=action["movie_file"]
                        )
                        if film_id:
                            results["imported"].append({
                                "title": title,
                                "year": year,
                                "film_id": film_id,
                                "status": "imported",
                                "path": action["movie_file"]
                            })
                        else:
                            results["failed"].append({
                                "title": title,
                                "reason": "Database import failed"
                            })
                    else:
                        # Original file-moving import (for local filesystem)
                        rel_path_str = action["movie_file"].replace("\\", "/")
                        movie_rel_path = Path(rel_path_str)
                        movie_full_path = self.root_path / movie_rel_path

                        if not movie_full_path.exists():
                            results["failed"].append({
                                "title": title,
                                "reason": f"File not found: {movie_full_path}"
                            })
                            continue

                        film_id = self.importer.import_movie(movie_full_path)
                        if film_id:
                            results["imported"].append({
                                "title": title,
                                "year": year,
                                "film_id": film_id,
                                "status": "imported"
                            })
                        else:
                            results["failed"].append({
                                "title": title,
                                "reason": "Database import failed"
                            })

            except Exception as e:
                results["failed"].append({
                    "title": action.get("title", "Unknown"),
                    "reason": str(e)
                })

        return results

    def _import_metadata_only(self, title: str, year: Optional[int], file_path: str) -> Optional[int]:
        """Import film metadata without moving files.

        Args:
            title: Film title
            year: Release year
            file_path: Original file path from snapshot

        Returns:
            Film ID if successful, None otherwise
        """
        from .models import FilmCreate

        film_create = FilmCreate(
            title=title,
            release_date=f"{year}-01-01" if year else None,
            file_path=file_path  # Store original path from snapshot
        )

        try:
            film_id = self.db.add_film(film_create)
            return film_id
        except Exception as e:
            raise Exception(f"Failed to add film to database: {e}")
