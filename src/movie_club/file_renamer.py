"""Rename individual video files within film directories."""

import re
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any
from collections import defaultdict


class FileRenamer:
    """Rename video files to standard format within film directories."""

    VIDEO_EXTENSIONS = {".mkv", ".mp4", ".avi", ".mov", ".flv", ".wmv", ".webm"}

    def __init__(self, storage_root: str):
        """Initialize file renamer.

        Args:
            storage_root: Root path to network storage
        """
        self.storage_root = Path(storage_root)

    def discover_film_directories(self) -> List[Path]:
        """Find all directories containing video files.

        Returns:
            List of paths to film directories
        """
        film_dirs = []

        for dirpath, dirnames, filenames in sorted(self.storage_root.rglob("*")):
            if not Path(dirpath).is_dir():
                continue

            # Check if this directory has video files
            video_files = [
                f for f in filenames
                if Path(f).suffix.lower() in self.VIDEO_EXTENSIONS
            ]

            if video_files:
                # This directory contains videos
                film_dirs.append(Path(dirpath))
                # Don't recurse further
                dirnames.clear()

        return sorted(film_dirs)

    def parse_directory_name(self, dir_path: Path) -> Tuple[str, Optional[int]]:
        """Parse directory name to extract title and year.

        Args:
            dir_path: Path to directory

        Returns:
            Tuple of (title, year)
        """
        dirname = dir_path.name

        # Try pattern 1: "Title (Year)"
        match = re.match(r"^(.+?)\s*\((\d{4})\)$", dirname)
        if match:
            title = match.group(1).strip()
            year = int(match.group(2))
            return (title, year)

        # Try pattern 2: "Title_Year" or "Title Year"
        match = re.match(r"^(.+?)[\s_]+(\d{4})$", dirname)
        if match:
            title = match.group(1).strip().replace("_", " ")
            year = int(match.group(2))
            return (title, year)

        # No year found
        title = dirname.replace("_", " ").strip()
        return (title, None)

    def analyze_video_files(self, dir_path: Path) -> Dict[str, Any]:
        """Analyze video files in a directory.

        Args:
            dir_path: Path to directory

        Returns:
            Analysis with file categorization and renaming plan
        """
        video_files = [
            f for f in sorted(dir_path.iterdir())
            if f.is_file() and f.suffix.lower() in self.VIDEO_EXTENSIONS
        ]

        title, year = self.parse_directory_name(dir_path)

        analysis = {
            "directory": str(dir_path.relative_to(self.storage_root)),
            "title": title,
            "year": year,
            "current_files": [f.name for f in video_files],
            "rename_plan": [],
            "needs_renaming": False
        }

        if len(video_files) == 0:
            return analysis

        if len(video_files) == 1:
            # Single file - check if it needs renaming
            old_name = video_files[0].name
            new_name = self._generate_filename(title, year, None)

            if old_name != new_name:
                analysis["rename_plan"].append({
                    "old_name": old_name,
                    "new_name": new_name,
                    "type": "single"
                })
                analysis["needs_renaming"] = True

        else:
            # Multiple files - likely multipart or resolution variants
            # Detect pattern
            pattern_analysis = self._detect_file_pattern(video_files)

            if pattern_analysis["type"] == "multipart":
                # cd1, cd2, disc1, part1, etc.
                for idx, file_path in enumerate(video_files, 1):
                    old_name = file_path.name
                    new_name = self._generate_filename(title, year, part_number=idx)

                    analysis["rename_plan"].append({
                        "old_name": old_name,
                        "new_name": new_name,
                        "type": "multipart",
                        "part_number": idx
                    })
                    analysis["needs_renaming"] = True

            elif pattern_analysis["type"] == "resolution_variants":
                # 1080p, 720p, etc.
                for file_path in video_files:
                    old_name = file_path.name
                    resolution = pattern_analysis["resolutions"].get(old_name)
                    new_name = self._generate_filename(title, year, resolution=resolution)

                    analysis["rename_plan"].append({
                        "old_name": old_name,
                        "new_name": new_name,
                        "type": "resolution_variant",
                        "resolution": resolution
                    })
                    analysis["needs_renaming"] = True

            else:
                # Unknown pattern - number them sequentially
                for idx, file_path in enumerate(video_files, 1):
                    old_name = file_path.name
                    new_name = self._generate_filename(title, year, part_number=idx)

                    analysis["rename_plan"].append({
                        "old_name": old_name,
                        "new_name": new_name,
                        "type": "sequential",
                        "part_number": idx
                    })
                    analysis["needs_renaming"] = True

        return analysis

    def _detect_file_pattern(self, video_files: List[Path]) -> Dict[str, Any]:
        """Detect pattern in multiple video files.

        Args:
            video_files: List of video file paths

        Returns:
            Pattern analysis
        """
        filenames = [f.name for f in video_files]

        # Check for multipart pattern (cd1, cd2, disc1, part1, etc.)
        multipart_pattern = re.compile(r'(cd|disc|part|volume|disk)\s*(\d+)', re.IGNORECASE)
        multipart_matches = []

        for filename in filenames:
            match = multipart_pattern.search(filename)
            if match:
                multipart_matches.append(filename)

        if len(multipart_matches) == len(filenames):
            # All files match multipart pattern
            return {"type": "multipart"}

        # Check for resolution pattern (1080p, 720p, 480p, etc.)
        resolution_pattern = re.compile(r'(\d+p)', re.IGNORECASE)
        resolutions = {}
        resolution_matches = []

        for filename in filenames:
            match = resolution_pattern.search(filename)
            if match:
                resolution = match.group(1).lower()
                resolutions[filename] = resolution
                resolution_matches.append(filename)

        if len(resolution_matches) >= 2:
            # Multiple resolution variants
            return {
                "type": "resolution_variants",
                "resolutions": resolutions
            }

        # Unknown pattern
        return {"type": "unknown"}

    def _generate_filename(
        self,
        title: str,
        year: Optional[int],
        part_number: Optional[int] = None,
        resolution: Optional[str] = None
    ) -> str:
        """Generate standardized filename.

        Args:
            title: Film title
            year: Release year
            part_number: Part number if multipart
            resolution: Resolution if variant

        Returns:
            Generated filename
        """
        # Build base name
        if year:
            base = f"{title} ({year})"
        else:
            base = title

        # Add part number if provided
        if part_number is not None:
            base += f" Part {part_number}"

        # Add resolution if provided
        if resolution:
            base += f" ({resolution})"

        # Keep original extension (we'll preserve it during rename)
        return base

    def get_renaming_plan(self) -> List[Dict[str, Any]]:
        """Get complete renaming plan for all film directories.

        Returns:
            List of directories with their renaming plans
        """
        film_dirs = self.discover_film_directories()
        plan = []

        for dir_path in film_dirs:
            analysis = self.analyze_video_files(dir_path)
            if analysis["needs_renaming"]:
                plan.append(analysis)

        return plan

    def print_plan(self, plan: Optional[List[Dict[str, Any]]] = None) -> None:
        """Print renaming plan in human-readable format.

        Args:
            plan: Renaming plan, or None to generate one
        """
        if plan is None:
            plan = self.get_renaming_plan()

        if not plan:
            print("\n✓ All video files are properly named")
            return

        print("\n" + "=" * 100)
        print(f"FILE RENAMING PLAN ({len(plan)} directories need renaming)")
        print("=" * 100)

        total_files = sum(len(p["rename_plan"]) for p in plan)
        print(f"Total files to rename: {total_files}\n")

        for i, dir_plan in enumerate(plan, 1):
            year_str = f" ({dir_plan['year']})" if dir_plan["year"] else ""
            print(f"\n{i}. {dir_plan['title']}{year_str}")
            print(f"   Directory: {dir_plan['directory']}")
            print(f"   Current files: {len(dir_plan['current_files'])}")
            print()

            for rename_op in dir_plan["rename_plan"]:
                print(f"   {rename_op['old_name']}")
                print(f"   → {rename_op['new_name']}")
                print()

        print("=" * 100)

    def apply_renames(self, plan: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Apply renaming operations.

        Args:
            plan: Renaming plan, or None to generate one

        Returns:
            Results with success/failure counts
        """
        if plan is None:
            plan = self.get_renaming_plan()

        results = {
            "success": 0,
            "failed": 0,
            "errors": []
        }

        for dir_plan in plan:
            dir_path = self.storage_root / dir_plan["directory"]

            if not dir_path.exists():
                results["failed"] += len(dir_plan["rename_plan"])
                results["errors"].append(f"Directory not found: {dir_path}")
                continue

            for rename_op in dir_plan["rename_plan"]:
                old_path = dir_path / rename_op["old_name"]
                extension = old_path.suffix
                new_filename = rename_op["new_name"] + extension
                new_path = dir_path / new_filename

                try:
                    old_path.rename(new_path)
                    results["success"] += 1
                except Exception as e:
                    results["failed"] += 1
                    results["errors"].append(
                        f"Failed to rename {old_path.name}: {str(e)}"
                    )

        return results
