"""Scan and analyze network storage for import preparation."""

import re
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from collections import defaultdict


class StorageScanner:
    """Analyze storage structure and identify formatting issues."""

    VIDEO_EXTENSIONS = {".mkv", ".mp4", ".avi", ".mov", ".flv", ".wmv", ".webm"}

    def __init__(self, storage_root: str):
        """Initialize scanner.

        Args:
            storage_root: Root path to network storage
        """
        self.storage_root = Path(storage_root)

    def scan_all_directories(self) -> Dict[str, Any]:
        """Scan entire storage and categorize directories.

        Returns:
            Analysis report with all directories and their contents
        """
        report = {
            "region_dirs": [],  # Top-level region/genre directories
            "film_dirs": [],    # Directories with video files
            "empty_dirs": [],   # Empty directories
            "nested_structure": defaultdict(list)
        }

        if not self.storage_root.exists():
            return report

        # Scan top level
        for item in sorted(self.storage_root.iterdir()):
            if not item.is_dir():
                continue

            rel_path = item.relative_to(self.storage_root)
            dir_analysis = self._analyze_directory(item)

            if dir_analysis["is_region_or_category"]:
                report["region_dirs"].append({
                    "name": item.name,
                    "path": str(rel_path),
                    "subdirs": dir_analysis["subdirs"],
                    "film_count": dir_analysis["film_count"],
                    "nested": dir_analysis["nested_structure"]
                })

        # Find all film directories (those with video files)
        for dirpath, dirnames, filenames in os.walk(self.storage_root):
            video_files = [
                f for f in filenames
                if Path(f).suffix.lower() in self.VIDEO_EXTENSIONS
            ]

            if video_files:
                dir_path = Path(dirpath)
                rel_path = dir_path.relative_to(self.storage_root)
                dir_name = dir_path.name

                # Check if name is properly formatted
                is_properly_named = self._is_properly_named(dir_name)

                report["film_dirs"].append({
                    "name": dir_name,
                    "path": str(rel_path),
                    "video_files": len(video_files),
                    "is_properly_named": is_properly_named,
                    "parsing_result": self._parse_dir_name(dir_name),
                    "filenames": sorted([f for f in filenames if Path(f).suffix.lower() in self.VIDEO_EXTENSIONS])
                })

                # Don't recurse into film directories
                dirnames.clear()

        return report

    def _analyze_directory(self, dir_path: Path) -> Dict[str, Any]:
        """Analyze a single directory.

        Args:
            dir_path: Path to directory

        Returns:
            Analysis of the directory
        """
        subdirs = []
        has_videos = False
        nested_structure = defaultdict(int)

        try:
            items = list(dir_path.iterdir())
        except PermissionError:
            return {
                "is_region_or_category": False,
                "subdirs": [],
                "film_count": 0,
                "nested_structure": {}
            }

        for item in items:
            if item.is_dir():
                subdirs.append(item.name)
            elif item.suffix.lower() in self.VIDEO_EXTENSIONS:
                has_videos = True

        # Count nested films
        for subdir in subdirs:
            sub_path = dir_path / subdir
            try:
                for item in sub_path.iterdir():
                    if item.is_file() and item.suffix.lower() in self.VIDEO_EXTENSIONS:
                        nested_structure[subdir] += 1
            except PermissionError:
                pass

        # Directory is region/category if it has subdirs but no direct videos
        is_region = len(subdirs) > 0 and not has_videos

        return {
            "is_region_or_category": is_region,
            "subdirs": subdirs,
            "film_count": sum(nested_structure.values()),
            "nested_structure": dict(nested_structure)
        }

    def _is_properly_named(self, dirname: str) -> bool:
        """Check if directory name is properly formatted for import.

        Expected formats:
        - "Movie Title"
        - "Movie Title (Year)"
        - "Movie Title_Year"

        Args:
            dirname: Directory name

        Returns:
            True if properly named
        """
        # Pattern 1: "Title (Year)"
        if re.match(r"^.+?\s*\(\d{4}\)$", dirname):
            return True

        # Pattern 2: "Title_Year" or "Title Year"
        if re.match(r"^.+?[\s_]+\d{4}$", dirname):
            return True

        # Pattern 3: Just a title (at least somewhat meaningful)
        # Should not look like a category (e.g., "European film", "Japanese film")
        is_category = any(
            word in dirname.lower()
            for word in ["film", "movie", "cinema", "collection", "folder"]
        )

        # Basic title (3+ chars, not a category)
        if len(dirname) >= 3 and not is_category:
            return True

        return False

    def _parse_dir_name(self, dirname: str) -> Dict[str, Any]:
        """Attempt to parse directory name.

        Args:
            dirname: Directory name

        Returns:
            Parsed result with title and year
        """
        # Try pattern 1: "Title (Year)"
        match = re.match(r"^(.+?)\s*\((\d{4})\)$", dirname)
        if match:
            return {
                "title": match.group(1).strip(),
                "year": int(match.group(2)),
                "format": "Title (Year)"
            }

        # Try pattern 2: "Title_Year" or "Title Year"
        match = re.match(r"^(.+?)[\s_]+(\d{4})$", dirname)
        if match:
            return {
                "title": match.group(1).strip().replace("_", " "),
                "year": int(match.group(2)),
                "format": "Title_Year"
            }

        # Just title
        return {
            "title": dirname.replace("_", " "),
            "year": None,
            "format": "Title_only"
        }

    def get_summary(self) -> str:
        """Get formatted summary of scan results.

        Returns:
            Formatted report string
        """
        report = self.scan_all_directories()

        lines = [
            "\n" + "=" * 80,
            "STORAGE ANALYSIS REPORT",
            "=" * 80,
            ""
        ]

        # Region directories summary
        lines.append(f"Region/Category Directories: {len(report['region_dirs'])}")
        lines.append("-" * 80)
        for region in report["region_dirs"]:
            lines.append(f"  {region['name']}")
            lines.append(f"    Subdirectories: {len(region['subdirs'])}")
            lines.append(f"    Films: {region['film_count']}")
            if region["nested"]:
                for subdir, count in sorted(region["nested"].items()):
                    lines.append(f"      - {subdir}: {count} films")
        lines.append("")

        # Film directories analysis
        properly_named = sum(1 for f in report["film_dirs"] if f["is_properly_named"])
        needs_rename = len(report["film_dirs"]) - properly_named

        lines.append(f"Film Directories Found: {len(report['film_dirs'])}")
        lines.append(f"  ✓ Properly named: {properly_named}")
        lines.append(f"  ✗ Need renaming: {needs_rename}")
        lines.append("-" * 80)

        # Show films that need renaming
        if needs_rename > 0:
            lines.append("\nDirectories that need renaming:")
            for film in report["film_dirs"]:
                if not film["is_properly_named"]:
                    parse_result = film["parsing_result"]
                    lines.append(f"\n  Current: {film['name']}")
                    lines.append(f"  Path: {film['path']}")
                    lines.append(f"  Videos: {film['video_files']}")
                    suggested = f"{parse_result['title']}"
                    if parse_result["year"]:
                        suggested += f" ({parse_result['year']})"
                    lines.append(f"  Suggested: {suggested}")
                    lines.append("")

        lines.append("\n" + "=" * 80)
        return "\n".join(lines)

    def get_renaming_plan(self) -> List[Dict[str, str]]:
        """Generate a plan for renaming directories to standard format.

        Returns:
            List of rename operations
        """
        report = self.scan_all_directories()
        plan = []

        for film in report["film_dirs"]:
            if not film["is_properly_named"]:
                parse_result = film["parsing_result"]

                # Suggest new name
                if parse_result["year"]:
                    new_name = f"{parse_result['title']} ({parse_result['year']})"
                else:
                    new_name = parse_result["title"]

                plan.append({
                    "old_path": film["path"],
                    "old_name": film["name"],
                    "new_name": new_name,
                    "reason": f"Current format: {parse_result['format']}"
                })

        return plan
