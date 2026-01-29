#!/usr/bin/env python3
"""Standalone snapshot tool for Windows - run this from PowerShell to snapshot your external drive."""

import sys
import json
from pathlib import Path
from datetime import datetime
import os


def scan_directory(root_path: str) -> dict:
    """Scan directory and create snapshot."""
    # Handle Windows paths with backslashes
    root_path = str(root_path).replace("\\\\", "\\")
    root = Path(root_path)

    if not root.exists():
        print(f"Error: Path does not exist: {root_path}")
        print(f"Expanded path: {root.absolute()}")
        print(f"Current directory: {Path.cwd()}")
        sys.exit(1)

    snapshot_data = {
        "root_path": str(root),
        "timestamp": datetime.now().isoformat(),
        "files": [],
        "directories": [],
        "statistics": {}
    }

    file_count = 0
    dir_count = 0
    by_extension = {}

    print(f"Scanning: {root_path}")

    for current_dir, dirs, files in os.walk(root):
        # Track directories
        for dirname in dirs:
            dir_count += 1
            rel_path = Path(current_dir).relative_to(root) / dirname
            snapshot_data["directories"].append(str(rel_path))

        # Track files
        for filename in files:
            file_count += 1
            file_path = Path(current_dir) / filename
            rel_path = file_path.relative_to(root)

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
                snapshot_data["files"].append(file_entry)

                # Track by extension
                ext = file_path.suffix.lower()
                if ext not in by_extension:
                    by_extension[ext] = 0
                by_extension[ext] += 1

                if file_count % 100 == 0:
                    print(f"  Scanned {file_count} files...")

            except (OSError, IOError) as e:
                print(f"Warning: Could not stat {file_path}: {e}")

    # Calculate statistics
    snapshot_data["statistics"] = {
        "total_files": file_count,
        "total_directories": dir_count,
        "total_size_bytes": sum(f.get("size_bytes", 0) for f in snapshot_data["files"]),
        "files_by_extension": by_extension
    }

    return snapshot_data


def main():
    """Create a snapshot of a directory."""
    if len(sys.argv) < 2:
        print("Usage: python snapshot_drive.py <path> [output_file]")
        print()
        print("Examples:")
        print("  python snapshot_drive.py E:\\Videos\\MovieLibrary")
        print("  python snapshot_drive.py E:\\Videos\\MovieLibrary data/snapshot.json")
        sys.exit(1)

    source_path = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else "data/drive_snapshot.json"

    # Create snapshot
    snapshot = scan_directory(source_path)

    # Save to file
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as f:
        json.dump(snapshot, f, indent=2)

    # Print summary
    stats = snapshot["statistics"]
    print(f"\n✓ Snapshot saved: {output_path}")
    print(f"\nSummary:")
    print(f"  Total files: {stats['total_files']}")
    print(f"  Total directories: {stats['total_directories']}")
    print(f"  Total size: {stats['total_size_bytes'] / (1024**3):.2f} GB")
    print(f"\nTop file types:")

    for ext, count in sorted(stats["files_by_extension"].items(), key=lambda x: -x[1])[:10]:
        print(f"  {ext or '(no extension)'}: {count}")


if __name__ == "__main__":
    main()
