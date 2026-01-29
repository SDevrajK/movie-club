"""Import movies from network storage using directory-based approach."""

import re
import os
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any
from .database import FilmDatabase
from .models import FilmCreate
from .importer import MovieImporter


class NetworkImporter:
    """Import movies from network storage where one directory = one film."""

    # Video file extensions
    VIDEO_EXTENSIONS = {".mkv", ".mp4", ".avi", ".mov", ".flv", ".wmv", ".webm"}
    # Subtitle extensions
    SUBTITLE_EXTENSIONS = {".srt", ".ass", ".ssa", ".sub", ".vtt"}
    # Poster extensions
    POSTER_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".gif"}

    def __init__(self, db: FilmDatabase, storage_root: str):
        """Initialize network importer.

        Args:
            db: FilmDatabase instance
            storage_root: Root path to network storage (e.g., /mnt/films/)
        """
        self.db = db
        self.storage_root = Path(storage_root)
        self.importer = MovieImporter(db, str(self.storage_root))

    def discover_film_directories(self) -> List[Path]:
        """Discover all directories containing video files.

        Returns:
            List of paths to directories containing films
        """
        film_dirs = []

        for dirpath, dirnames, filenames in os.walk(self.storage_root):
            # Check if this directory has video files
            video_files = [
                f for f in filenames
                if Path(f).suffix.lower() in self.VIDEO_EXTENSIONS
            ]

            if video_files:
                # This directory contains videos → it's a film directory
                film_dirs.append(Path(dirpath))
                # Don't recurse into subdirs of film directories
                dirnames.clear()

        return sorted(film_dirs)

    def parse_directory_name(self, dir_path: Path) -> Tuple[str, Optional[int]]:
        """Parse directory name to extract title and year.

        Supports formats:
        - "Movie Title (Year)"
        - "Movie Title_Year"
        - "Movie Title Year"
        - Falls back to directory name if no year found

        Args:
            dir_path: Path to directory

        Returns:
            Tuple of (title, year)
        """
        dirname = dir_path.name

        # Try parsing with parentheses: "Title (Year)"
        match = re.match(r"^(.+?)\s*\((\d{4})\)$", dirname)
        if match:
            title = match.group(1).strip()
            year = int(match.group(2))
            return (title, year)

        # Try parsing with underscore or space before year: "Title_Year" or "Title Year"
        match = re.match(r"^(.+?)[\s_]+(\d{4})$", dirname)
        if match:
            title = match.group(1).strip().replace("_", " ")
            year = int(match.group(2))
            return (title, year)

        # No year found, return directory name as title
        title = dirname.replace("_", " ").strip()
        return (title, None)

    def categorize_files(self, dir_path: Path) -> Dict[str, List[Dict[str, Any]]]:
        """Categorize files in a film directory.

        Returns categorized files with detection of multipart and resolution variants.

        Args:
            dir_path: Path to film directory

        Returns:
            Dict with categorized files
        """
        result = {
            "primary": [],
            "multipart": [],
            "resolution_variants": [],
            "subtitles": [],
            "posters": []
        }

        if not dir_path.exists():
            return result

        files = sorted(dir_path.iterdir())
        video_files = [
            f for f in files
            if f.is_file() and f.suffix.lower() in self.VIDEO_EXTENSIONS
        ]

        # Detect multipart films (cd1, cd2, disc1, part1, etc.)
        multipart_pattern = re.compile(r'(cd|disc|part)\s*(\d+)', re.IGNORECASE)

        for vf in video_files:
            match = multipart_pattern.search(vf.name)
            if match:
                part_num = int(match.group(2))
                result["multipart"].append({
                    "path": str(vf.relative_to(self.storage_root)),
                    "filename": vf.name,
                    "part_number": part_num
                })
            else:
                result["primary"].append({
                    "path": str(vf.relative_to(self.storage_root)),
                    "filename": vf.name
                })

        # Detect resolution variants (e.g., 1080p, 720p)
        if len(result["primary"]) > 1:
            resolution_pattern = re.compile(r'(\d+p)', re.IGNORECASE)
            variants = []
            for entry in result["primary"]:
                match = resolution_pattern.search(entry["filename"])
                if match:
                    entry["resolution"] = match.group(1)
                    variants.append(entry)

            if len(variants) > 1:
                # Multiple resolution variants detected
                result["resolution_variants"] = variants
                result["primary"] = [
                    e for e in result["primary"] if e not in variants
                ]

        # Categorize subtitles
        for f in files:
            if f.is_file() and f.suffix.lower() in self.SUBTITLE_EXTENSIONS:
                result["subtitles"].append({
                    "path": str(f.relative_to(self.storage_root)),
                    "filename": f.name
                })
            elif f.is_file() and f.suffix.lower() in self.POSTER_EXTENSIONS:
                result["posters"].append({
                    "path": str(f.relative_to(self.storage_root)),
                    "filename": f.name
                })

        return result

    def get_import_plan(self) -> List[Dict[str, Any]]:
        """Generate import plan for all discovered film directories.

        Returns:
            List of import actions (one per directory)
        """
        film_dirs = self.discover_film_directories()
        plan = []

        for dir_path in film_dirs:
            title, year = self.parse_directory_name(dir_path)
            categorized = self.categorize_files(dir_path)

            # Create import action
            action = {
                "directory": str(dir_path.relative_to(self.storage_root)),
                "title": title,
                "year": year,
                "primary_files": categorized["primary"],
                "multipart_files": categorized["multipart"],
                "resolution_variants": categorized["resolution_variants"],
                "subtitles": categorized["subtitles"],
                "posters": categorized["posters"],
                "total_video_files": len(categorized["primary"]) + len(categorized["multipart"]) + len(categorized["resolution_variants"])
            }

            plan.append(action)

        return plan

    def print_plan(self, plan: Optional[List[Dict[str, Any]]] = None) -> None:
        """Print import plan in human-readable format.

        Args:
            plan: Import plan, or None to generate one
        """
        if plan is None:
            plan = self.get_import_plan()

        if not plan:
            print("No films found in storage")
            return

        print(f"\n{'='*80}")
        print(f"Network Import Plan ({len(plan)} directories)")
        print(f"{'='*80}\n")

        for i, action in enumerate(plan, 1):
            year_str = f" ({action['year']})" if action["year"] else ""
            print(f"{i:3d}. {action['title']}{year_str}")
            print(f"     Directory: {action['directory']}")
            print(f"     Files: {action['total_video_files']} video files", end="")

            if action["multipart_files"]:
                print(f" ({len(action['multipart_files'])} multipart parts)", end="")
            if action["resolution_variants"]:
                print(f" ({len(action['resolution_variants'])} resolutions)", end="")

            print()

            if action["subtitles"]:
                print(f"     Subtitles: {len(action['subtitles'])} file(s)")
            if action["posters"]:
                print(f"     Posters: {len(action['posters'])} file(s)")

            print()

    def import_from_plan(
        self,
        plan: Optional[List[Dict[str, Any]]] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """Import films according to plan.

        Args:
            plan: Import plan, or None to generate one
            dry_run: If True, only simulate the import

        Returns:
            Results dictionary with imported and failed lists
        """
        if plan is None:
            plan = self.get_import_plan()

        results = {
            "imported": [],
            "failed": [],
            "dry_run": dry_run,
            "total": len(plan)
        }

        for action in plan:
            try:
                title = action.get("title")
                year = action.get("year")
                directory = action.get("directory")

                if not title:
                    results["failed"].append({
                        "directory": directory,
                        "reason": "Could not parse title from directory name"
                    })
                    continue

                if dry_run:
                    results["imported"].append({
                        "title": title,
                        "year": year,
                        "directory": directory,
                        "status": "would_import",
                        "files": action["total_video_files"]
                    })
                else:
                    # Create film entry
                    film_create = FilmCreate(
                        title=title,
                        release_date=f"{year}-01-01" if year else None,
                        directory_path=directory,
                        file_path=str(
                            self.storage_root / Path(directory) /
                            (action["primary_files"][0]["filename"] if action["primary_files"] else "")
                        )
                    )

                    try:
                        film_id = self.db.add_film(film_create)

                        # Add all video files to film_files table
                        for file_entry in action["primary_files"]:
                            self.db.add_film_file(
                                film_id=film_id,
                                file_path=file_entry["path"],
                                file_type="primary"
                            )

                        for file_entry in action["multipart_files"]:
                            self.db.add_film_file(
                                film_id=film_id,
                                file_path=file_entry["path"],
                                file_type="multipart",
                                part_number=file_entry.get("part_number")
                            )

                        for file_entry in action["resolution_variants"]:
                            self.db.add_film_file(
                                film_id=film_id,
                                file_path=file_entry["path"],
                                file_type="resolution_variant",
                                resolution=file_entry.get("resolution")
                            )

                        results["imported"].append({
                            "title": title,
                            "year": year,
                            "film_id": film_id,
                            "directory": directory,
                            "status": "imported",
                            "files": action["total_video_files"]
                        })

                    except Exception as e:
                        results["failed"].append({
                            "title": title,
                            "directory": directory,
                            "reason": f"Database error: {str(e)}"
                        })

            except Exception as e:
                results["failed"].append({
                    "directory": action.get("directory", "Unknown"),
                    "reason": str(e)
                })

        return results
