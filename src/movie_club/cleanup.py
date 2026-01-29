"""Cleanup utilities for identifying non-film files in snapshots."""

import re
from pathlib import Path
from typing import Dict, List, Any, Tuple


class SnapshotCleaner:
    """Analyze and clean snapshots by identifying suspicious files."""

    # Patterns for trailers
    TRAILER_PATTERNS = [
        r"trailer",
        r"bande annonce",
        r"official trailer",
    ]

    # Patterns for YouTube downloads
    YOUTUBE_PATTERNS = [
        r"y2mate",
        r"youtube",
        r"yt\.dl",
    ]

    # Patterns for tech-spec naming (downloaded files with codec info)
    TECHSPEC_PATTERNS = [
        r"\d{3,4}p",  # 1080p, 720p, 480p, etc
        r"bluray|blu-ray",
        r"x264|x265|h\.?264|h\.?265",
        r"aac|ac3|dts",
        r"yts\.am|yts\.mx",
        r"\[yts\.am\]|\[yts\.mx\]",
        r"hdtv|webrip|dvdrip",
    ]

    def __init__(self, snapshot_data: Dict[str, Any]):
        """Initialize cleaner with snapshot data.

        Args:
            snapshot_data: Dictionary from DirectorySnapshot.load()
        """
        self.snapshot_data = snapshot_data
        self.files = snapshot_data.get("files", [])

    def categorize_files(self) -> Dict[str, List[Dict[str, Any]]]:
        """Categorize files into removal categories.

        Returns:
            Dictionary with categories and lists of files to remove
        """
        results = {
            "trailers": [],
            "youtube_downloads": [],
            "techspec_files": [],
            "suspicious": [],
            "keep": []
        }

        movie_extensions = {".mkv", ".mp4", ".avi", ".mov", ".flv", ".wmv", ".webm"}

        for file_entry in self.files:
            if file_entry["extension"].lower() not in movie_extensions:
                results["keep"].append(file_entry)
                continue

            filename = file_entry["filename"].lower()

            # Check trailers
            if any(re.search(pattern, filename, re.IGNORECASE) for pattern in self.TRAILER_PATTERNS):
                results["trailers"].append(file_entry)
                continue

            # Check YouTube downloads
            if any(re.search(pattern, filename, re.IGNORECASE) for pattern in self.YOUTUBE_PATTERNS):
                results["youtube_downloads"].append(file_entry)
                continue

            # Check tech-spec naming
            if any(re.search(pattern, filename, re.IGNORECASE) for pattern in self.TECHSPEC_PATTERNS):
                results["techspec_files"].append(file_entry)
                continue

            results["keep"].append(file_entry)

        return results

    def get_cleanup_report(self) -> str:
        """Generate human-readable cleanup report.

        Returns:
            Formatted report string
        """
        categories = self.categorize_files()

        report = []
        report.append("=" * 80)
        report.append("SNAPSHOT CLEANUP ANALYSIS")
        report.append("=" * 80)

        total_files = len(self.files)
        total_remove = sum(len(v) for k, v in categories.items() if k != "keep")
        total_keep = len(categories["keep"])

        report.append(f"\nSummary:")
        report.append(f"  Total movie files: {total_files}")
        report.append(f"  Files to REMOVE: {total_remove}")
        report.append(f"  Files to KEEP: {total_keep}")
        report.append("")

        # Trailers
        if categories["trailers"]:
            report.append(f"\n📹 TRAILERS ({len(categories['trailers'])} files):")
            report.append("-" * 80)
            for f in categories["trailers"][:10]:
                report.append(f"  • {f['filename']}")
            if len(categories["trailers"]) > 10:
                report.append(f"  ... and {len(categories['trailers']) - 10} more")

        # YouTube downloads
        if categories["youtube_downloads"]:
            report.append(f"\n📺 YOUTUBE DOWNLOADS ({len(categories['youtube_downloads'])} files):")
            report.append("-" * 80)
            for f in categories["youtube_downloads"][:10]:
                report.append(f"  • {f['filename']}")
            if len(categories["youtube_downloads"]) > 10:
                report.append(f"  ... and {len(categories['youtube_downloads']) - 10} more")

        # Tech-spec files
        if categories["techspec_files"]:
            report.append(f"\n💾 TECH-SPEC NAMING ({len(categories['techspec_files'])} files):")
            report.append(
                "  (Files with codec/resolution info like '1080p.BluRay.x264-[YTS.AM]')"
            )
            report.append("-" * 80)
            for f in categories["techspec_files"][:10]:
                report.append(f"  • {f['filename']}")
            if len(categories["techspec_files"]) > 10:
                report.append(f"  ... and {len(categories['techspec_files']) - 10} more")

        # Suspicious
        if categories["suspicious"]:
            report.append(f"\n⚠️  SUSPICIOUS ({len(categories['suspicious'])} files):")
            report.append("-" * 80)
            for f in categories["suspicious"][:10]:
                report.append(f"  • {f['filename']}")
            if len(categories["suspicious"]) > 10:
                report.append(f"  ... and {len(categories['suspicious']) - 10} more")

        report.append("\n" + "=" * 80)
        report.append(f"Action: Remove {total_remove} files, keep {total_keep} films")
        report.append("=" * 80)

        return "\n".join(report)

    def get_removal_list(self) -> List[str]:
        """Get list of files to remove.

        Returns:
            List of file paths to remove
        """
        categories = self.categorize_files()
        removal_files = []

        for category in ["trailers", "youtube_downloads", "techspec_files", "suspicious"]:
            removal_files.extend([f["path"] for f in categories[category]])

        return sorted(removal_files)

    def get_filtered_snapshot(self) -> Dict[str, Any]:
        """Get a new snapshot with cleaned files only.

        Returns:
            New snapshot dictionary with only files to keep
        """
        categories = self.categorize_files()
        filtered_files = categories["keep"]

        # Rebuild snapshot with filtered files
        filtered_snapshot = self.snapshot_data.copy()
        filtered_snapshot["files"] = filtered_files

        # Recalculate statistics
        by_extension = {}
        total_size = 0

        for f in filtered_files:
            ext = f["extension"].lower()
            by_extension[ext] = by_extension.get(ext, 0) + 1
            total_size += f.get("size_bytes", 0)

        filtered_snapshot["statistics"] = {
            "total_files": len(filtered_files),
            "total_directories": len(self.snapshot_data.get("directories", [])),
            "total_size_bytes": total_size,
            "files_by_extension": by_extension
        }

        return filtered_snapshot
