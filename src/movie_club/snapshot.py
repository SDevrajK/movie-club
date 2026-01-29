"""Directory snapshot tool for scanning external drives.

Creates a JSON manifest of the directory structure that can be processed
by Claude Code without direct filesystem access.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime


class DirectorySnapshot:
    """Create and manage directory snapshots."""

    def __init__(self, root_path: str):
        """Initialize snapshot with root directory path.

        Args:
            root_path: Path to directory to snapshot
        """
        self.root_path = Path(root_path)
        self.snapshot_data = {
            "root_path": str(self.root_path),
            "timestamp": datetime.now().isoformat(),
            "files": [],
            "directories": [],
            "statistics": {}
        }

    def scan(self) -> Dict[str, Any]:
        """Scan directory structure and create snapshot.

        Returns:
            Snapshot dictionary with file listing and statistics
        """
        if not self.root_path.exists():
            raise ValueError(f"Path does not exist: {self.root_path}")

        # Walk directory tree
        file_count = 0
        dir_count = 0
        by_extension = {}

        for root, dirs, files in os.walk(self.root_path):
            # Track directories
            for dirname in dirs:
                dir_count += 1
                rel_path = Path(root).relative_to(self.root_path) / dirname
                self.snapshot_data["directories"].append(str(rel_path))

            # Track files
            for filename in files:
                file_count += 1
                file_path = Path(root) / filename
                rel_path = file_path.relative_to(self.root_path)

                try:
                    stat_info = file_path.stat()
                    file_entry = {
                        "path": str(rel_path),
                        "filename": filename,
                        "extension": file_path.suffix.lower(),
                        "size_bytes": stat_info.st_size,
                        "modified": datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
                        "is_file": file_path.is_file()
                    }
                    self.snapshot_data["files"].append(file_entry)

                    # Track by extension
                    ext = file_path.suffix.lower()
                    if ext not in by_extension:
                        by_extension[ext] = 0
                    by_extension[ext] += 1

                except (OSError, IOError) as e:
                    print(f"Warning: Could not stat {file_path}: {e}")

        # Calculate statistics
        self.snapshot_data["statistics"] = {
            "total_files": file_count,
            "total_directories": dir_count,
            "total_size_bytes": sum(f.get("size_bytes", 0) for f in self.snapshot_data["files"]),
            "files_by_extension": by_extension
        }

        return self.snapshot_data

    def save(self, output_path: str) -> str:
        """Save snapshot to JSON file.

        Args:
            output_path: Path where to save the snapshot file

        Returns:
            Path to saved file
        """
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)

        with open(output, "w") as f:
            json.dump(self.snapshot_data, f, indent=2)

        return str(output)

    @staticmethod
    def load(snapshot_path: str) -> Dict[str, Any]:
        """Load snapshot from JSON file.

        Args:
            snapshot_path: Path to snapshot JSON file

        Returns:
            Snapshot dictionary
        """
        with open(snapshot_path, "r") as f:
            return json.load(f)

    def get_movie_files(self) -> List[Dict[str, Any]]:
        """Get list of movie files from snapshot.

        Returns:
            List of files with movie extensions
        """
        movie_extensions = {".mkv", ".mp4", ".avi", ".mov", ".flv", ".wmv", ".webm"}
        return [
            f for f in self.snapshot_data["files"]
            if f["extension"] in movie_extensions
        ]

    def get_subtitle_files(self) -> List[Dict[str, Any]]:
        """Get list of subtitle files from snapshot.

        Returns:
            List of files with subtitle extensions
        """
        subtitle_extensions = {".srt", ".ass", ".ssa", ".sub", ".vtt"}
        return [
            f for f in self.snapshot_data["files"]
            if f["extension"] in subtitle_extensions
        ]

    def get_poster_files(self) -> List[Dict[str, Any]]:
        """Get list of poster files from snapshot.

        Returns:
            List of files with poster extensions
        """
        poster_extensions = {".jpg", ".jpeg", ".png", ".bmp", ".gif"}
        return [
            f for f in self.snapshot_data["files"]
            if f["extension"] in poster_extensions
        ]

    def summarize(self) -> str:
        """Get human-readable summary of snapshot.

        Returns:
            Summary text
        """
        stats = self.snapshot_data["statistics"]
        movie_files = self.get_movie_files()
        subtitle_files = self.get_subtitle_files()
        poster_files = self.get_poster_files()

        lines = [
            f"Directory Snapshot: {self.snapshot_data['root_path']}",
            f"Scanned: {self.snapshot_data['timestamp']}",
            "",
            "Summary:",
            f"  Total files: {stats['total_files']}",
            f"  Total directories: {stats['total_directories']}",
            f"  Total size: {stats['total_size_bytes'] / (1024**3):.2f} GB",
            "",
            "Media Files:",
            f"  Movie files: {len(movie_files)}",
            f"  Subtitle files: {len(subtitle_files)}",
            f"  Poster files: {len(poster_files)}",
            "",
            "Files by extension:",
        ]

        for ext, count in sorted(stats["files_by_extension"].items(), key=lambda x: -x[1])[:10]:
            lines.append(f"  {ext or '(no extension)'}: {count}")

        return "\n".join(lines)
