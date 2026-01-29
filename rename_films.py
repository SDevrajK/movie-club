#!/usr/bin/env python3
"""
Film Renaming Script for movie-club project.

This script analyzes a snapshot of film files and generates clean rename operations
following the convention:
  - Folders: "Movie Name (Year)"
  - Files: "Movie Name (Year) [Part X] [Resolution].ext"

Removes: release groups, codec info, download sites, director names, IMDb IDs, etc.
"""

import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from collections import defaultdict


@dataclass
class RenameOperation:
    """Represents a single file/folder rename operation."""
    old_path: str
    new_path: str
    reason: str
    is_directory: bool = False


class FilmRenamer:
    """Handles film file and folder renaming logic."""

    # Patterns to remove from filenames
    REMOVE_PATTERNS = [
        # Release groups
        r'\[YTS\.[A-Z]+\]',
        r'\[UTR\]',
        r'-YTS\.[A-Z]+',
        r'-soundbyte',
        r'-WiKi',
        r'-\[YTS\.[A-Z]+\]',
        r'Qman\[UTR\]',

        # Quality/codec info
        r'\.?1080p',
        r'\.?2160p',
        r'\.?720p',
        r'\.?4K',
        r'\.?BluRay',
        r'\.?WEBRip',
        r'\.?WEB',
        r'\.?ENSUBBED',
        r'\.?x264',
        r'\.?x265',
        r'\.?H264',
        r'\.?HEVC',
        r'\.?AAC5?\.1',
        r'\.?DTS',
        r'\.?CHINESE',
        r'\.?VXT',
        r'\.?MX',

        # Collection names
        r'\.?The\.Criterion\.Collection',
        r'\.?Criterion\.Collection',

        # IMDb IDs
        r'\{imdb-tt\d+\}',
        r'\(imdb-tt\d+\)',

        # Misc tags
        r'\(Original\)',
        r'\.?\[BluRay\]',
    ]

    def __init__(self, snapshot_path: str):
        """Load snapshot data."""
        with open(snapshot_path, 'r') as f:
            self.snapshot = json.load(f)

        self.video_exts = {'.mkv', '.mp4', '.avi', '.m4v'}
        self.operations: List[RenameOperation] = []

    def parse_movie_info(self, name: str) -> Optional[Tuple[str, str]]:
        """
        Extract movie title and year from a filename or folder name.
        Returns (title, year) or None if can't parse.
        """
        # Try to find year pattern (4 digits in parentheses or standalone)
        year_patterns = [
            r'\((\d{4})\)',  # (1999)
            r'\.(\d{4})\.',  # .1999.
            r'\s(\d{4})\s',  # 1999
            r'\.(\d{4})$',   # .1999 at end
        ]

        year = None
        for pattern in year_patterns:
            match = re.search(pattern, name)
            if match:
                year = match.group(1)
                # Extract title (everything before the year)
                title = name[:match.start()].strip()
                break

        if not year:
            # No year found, use whole name as title
            title = name

        # Clean up title
        title = self._clean_title(title)

        return (title, year) if title else None

    def _clean_title(self, title: str) -> str:
        """Clean up a movie title."""
        # Replace dots with spaces (common in file names)
        title = title.replace('.', ' ')

        # Replace underscores with spaces
        title = title.replace('_', ' ')

        # Remove director names in parentheses
        title = re.sub(r'\([^)]*\d{4}[^)]*\)', '', title)  # Keep (Year)
        title = re.sub(r'\([^)]+,\s*\d{4}\)', '', title)  # Remove (Director, Year)

        # Remove extra whitespace
        title = ' '.join(title.split())

        # Capitalize properly
        title = self._title_case(title)

        return title.strip()

    def _title_case(self, text: str) -> str:
        """Apply title case with exceptions for articles."""
        # Words that should stay lowercase (unless first word)
        lowercase_words = {'a', 'an', 'the', 'and', 'but', 'or', 'for', 'nor',
                          'on', 'at', 'to', 'by', 'of', 'in', 'with'}

        words = text.split()
        if not words:
            return text

        # First word is always capitalized
        result = [words[0].capitalize()]

        for word in words[1:]:
            if word.lower() in lowercase_words:
                result.append(word.lower())
            else:
                result.append(word.capitalize())

        return ' '.join(result)

    def clean_filename(self, filename: str, title: str, year: str) -> str:
        """Clean a filename while preserving extension and part numbers."""
        # Get extension
        ext = Path(filename).suffix
        name_without_ext = filename[:-len(ext)] if ext else filename

        # Check for multi-part indicator (CD1, CD2, Part1, etc.)
        part_match = re.search(r'(CD|Part|pt)[\s._-]?(\d+)', name_without_ext, re.IGNORECASE)
        part_str = f" [Part {part_match.group(2)}]" if part_match else ""

        # Check for resolution in the filename
        resolution_match = re.search(r'(1080p|2160p|720p|4K)', name_without_ext, re.IGNORECASE)
        resolution_str = f" [{resolution_match.group(1).upper()}]" if resolution_match else ""

        # Build clean filename
        clean_name = f"{title} ({year}){part_str}{resolution_str}{ext}"

        return clean_name

    def clean_folder_name(self, folder_name: str) -> str:
        """Clean a folder name to 'Movie Name (Year)' format."""
        # Parse movie info
        info = self.parse_movie_info(folder_name)
        if not info:
            return folder_name

        title, year = info
        if year:
            return f"{title} ({year})"
        else:
            return title

    def extract_quality_info(self, path: str, filename: str) -> tuple:
        """
        Extract quality/resolution and source info from path and filename.
        Returns (resolution, source, extras) tuple.
        """
        full_text = f"{path} {filename}".upper()

        # Resolution
        resolution = ''
        if '2160P' in full_text or '4K' in full_text:
            resolution = '4K'
        elif '1080P' in full_text:
            resolution = '1080p'
        elif '720P' in full_text:
            resolution = '720p'
        elif 'DVDRIP' in full_text:
            resolution = 'DVDRip'

        # Source
        source = ''
        if 'CRITERION' in full_text:
            source = 'Criterion'
        elif 'BLURAY' in full_text or 'BDRIP' in full_text:
            source = 'BluRay'
        elif 'WEBRIP' in full_text:
            source = 'WEBRip'
        elif 'WEB' in full_text:
            source = 'WEB'
        elif 'HDCAM' in full_text:
            source = 'HDCAM'

        # Codec/encoding
        codec = ''
        if 'X265' in full_text or 'HEVC' in full_text:
            codec = 'x265'
        elif 'X264' in full_text:
            codec = 'x264'
        elif 'XVID' in full_text:
            codec = 'XviD'

        # Extras/bonus content
        extras = ''
        if 'EXTRA' in full_text or 'BONUS' in full_text:
            extras = 'Extras'
        elif 'INTERVIEW' in full_text:
            extras = 'Interview'
        elif 'SAMPLE' in filename.upper():
            extras = 'Sample'

        return (resolution, source, codec, extras)

    def analyze_and_generate_renames(self) -> Dict[str, any]:
        """Analyze snapshot and generate all rename operations."""
        # Get all video files
        video_files = [f for f in self.snapshot['files']
                      if f['extension'] in self.video_exts]

        print(f"Analyzing {len(video_files)} video files...")

        # Group files by their parent directory
        files_by_dir = defaultdict(list)
        for file in video_files:
            parent = str(Path(file['path']).parent)
            files_by_dir[parent].append(file)

        # First pass: map all folders to their clean target names
        folder_mapping = {}  # old_folder -> clean_folder
        target_folders = defaultdict(list)  # clean_folder -> [old_folders]

        for dir_path, files in files_by_dir.items():
            if not dir_path or dir_path == '.':
                continue

            parts = dir_path.split('/')
            if len(parts) < 2:
                continue

            movie_folder = parts[-1]
            parent_path = '/'.join(parts[:-1])

            # Get clean folder name
            clean_folder = self.clean_folder_name(movie_folder)
            clean_folder_path = f"{parent_path}/{clean_folder}"

            folder_mapping[dir_path] = clean_folder_path
            target_folders[clean_folder_path].append(dir_path)

        # Second pass: process files, merging duplicates into single target folder
        for dir_path, files in files_by_dir.items():
            # Get the target folder (may be shared with other source folders)
            target_folder = folder_mapping.get(dir_path, dir_path)

            # Check if this folder will be merged with others
            source_folders = target_folders.get(target_folder, [dir_path])
            is_merged = len(source_folders) > 1

            for file in files:
                filename = file['filename']
                file_path = file['path']

                # Parse movie info from folder or filename
                parts = dir_path.split('/')
                movie_folder = parts[-1] if parts and parts[-1] else filename

                info = self.parse_movie_info(movie_folder)
                if not info:
                    info = self.parse_movie_info(filename)

                if not info:
                    continue

                title, year = info
                if not year:
                    continue

                # Extract quality from original folder path (for merged folders)
                quality = self.extract_quality_info(dir_path)

                # If multiple folders are being merged, ensure quality tag is in filename
                if is_merged and quality:
                    # Force quality tag in filename for merged folders
                    ext = Path(filename).suffix
                    name_without_ext = filename[:-len(ext)] if ext else filename

                    # Check for multi-part indicator
                    part_match = re.search(r'(CD|Part|pt)[\s._-]?(\d+)', name_without_ext, re.IGNORECASE)
                    part_str = f" [Part {part_match.group(2)}]" if part_match else ""

                    # Build clean filename with quality
                    clean_filename = f"{title} ({year}){part_str} [{quality}]{ext}"
                else:
                    # Generate clean filename normally
                    clean_filename = self.clean_filename(filename, title, year)

                # Create file rename operation
                old_file_path = file_path
                new_file_path = f"{target_folder}/{clean_filename}"

                if new_file_path != old_file_path:
                    reason = f"Clean filename: '{filename}' → '{clean_filename}'"
                    if is_merged:
                        reason += f" [Merged from {len(source_folders)} folders]"

                    self.operations.append(RenameOperation(
                        old_path=old_file_path,
                        new_path=new_file_path,
                        reason=reason,
                        is_directory=False
                    ))

        # Add folder operations (but not for merged folders - files handle the move)
        for target_folder, source_folders in target_folders.items():
            if len(source_folders) == 1:
                # Single folder rename
                old_folder = source_folders[0]
                if old_folder != target_folder:
                    parts = old_folder.split('/')
                    old_name = parts[-1]
                    new_name = target_folder.split('/')[-1]

                    self.operations.append(RenameOperation(
                        old_path=old_folder,
                        new_path=target_folder,
                        reason=f"Clean folder name: '{old_name}' → '{new_name}'",
                        is_directory=True
                    ))
            else:
                # Multiple folders merging - will be handled by file moves
                print(f"  Merging {len(source_folders)} folders into: {target_folder}")
                for src in source_folders:
                    print(f"    ← {src}")

        return {
            'total_operations': len(self.operations),
            'folder_renames': len([op for op in self.operations if op.is_directory]),
            'file_renames': len([op for op in self.operations if not op.is_directory]),
            'merged_folders': len([v for v in target_folders.values() if len(v) > 1]),
        }

    def save_rename_plan(self, output_path: str):
        """Save rename plan to JSON file."""
        plan = {
            'timestamp': self.snapshot['timestamp'],
            'source_root': self.snapshot['root_path'],
            'operations': [
                {
                    'old_path': op.old_path,
                    'new_path': op.new_path,
                    'reason': op.reason,
                    'is_directory': op.is_directory
                }
                for op in self.operations
            ],
            'statistics': {
                'total_operations': len(self.operations),
                'folder_renames': len([op for op in self.operations if op.is_directory]),
                'file_renames': len([op for op in self.operations if not op.is_directory]),
            }
        }

        with open(output_path, 'w') as f:
            json.dump(plan, f, indent=2)

        print(f"\n✓ Rename plan saved to: {output_path}")

    def print_summary(self, limit: int = 20):
        """Print summary of rename operations."""
        print("\n" + "="*80)
        print("RENAME PLAN SUMMARY")
        print("="*80)

        print(f"\nTotal operations: {len(self.operations)}")
        print(f"  Folder renames: {len([op for op in self.operations if op.is_directory])}")
        print(f"  File renames: {len([op for op in self.operations if not op.is_directory])}")

        print(f"\n--- First {limit} operations ---\n")
        for i, op in enumerate(self.operations[:limit], 1):
            type_str = "[DIR] " if op.is_directory else "[FILE]"
            print(f"{i}. {type_str}")
            print(f"   OLD: {op.old_path}")
            print(f"   NEW: {op.new_path}")
            print(f"   WHY: {op.reason}")
            print()

        if len(self.operations) > limit:
            print(f"... and {len(self.operations) - limit} more operations")
            print(f"    (see full plan in JSON file)")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python rename_films.py <snapshot_file> [output_plan]")
        print()
        print("Example:")
        print("  python rename_films.py data/films_snapshot.json data/rename_plan.json")
        sys.exit(1)

    snapshot_file = sys.argv[1]
    output_plan = sys.argv[2] if len(sys.argv) > 2 else "data/rename_plan.json"

    # Create renamer
    renamer = FilmRenamer(snapshot_file)

    # Analyze and generate renames
    stats = renamer.analyze_and_generate_renames()

    # Print summary
    renamer.print_summary(limit=20)

    # Save plan
    renamer.save_rename_plan(output_plan)

    print("\n" + "="*80)
    print("Next steps:")
    print("  1. Review the rename plan in:", output_plan)
    print("  2. Run execute_renames.py to apply changes (coming next)")
    print("="*80)


if __name__ == "__main__":
    main()
