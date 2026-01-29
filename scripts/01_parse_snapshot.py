#!/usr/bin/env python3
"""
Step 1: Parse snapshot and extract title/year from filenames.
Creates a preliminary metadata file with parsed information.
"""

import json
import re
from pathlib import Path
from typing import Optional, Tuple


def parse_title_year(text: str) -> Optional[Tuple[str, str]]:
    """
    Extract title and year from filename or folder name.
    Returns (title, year) or None.
    """
    # Common patterns
    patterns = [
        r'(.+?)[.\s_]*\((\d{4})\)',           # Title (1999)
        r'(.+?)[.\s_]*(\d{4})[.\s_]',         # Title 1999 ...
        r'(.+?)[.\s_]*\.(\d{4})\.',           # Title.1999.
        r'(.+?)[.\s_-]+(\d{4})[.\s_-]',       # Title - 1999 -
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            title = match.group(1)
            year = match.group(2)

            # Clean title
            title = title.replace('.', ' ').replace('_', ' ')
            title = re.sub(r'\s+', ' ', title)  # Normalize whitespace
            title = title.strip()

            # Remove common junk from title
            junk_patterns = [
                r'\s*\[.*?\]',  # Remove [tags]
                r'\s*\{.*?\}',  # Remove {tags}
                r'\s*1080p.*',  # Remove quality info
                r'\s*720p.*',
                r'\s*BluRay.*',
                r'\s*WEBRip.*',
                r'\s*x264.*',
                r'\s*x265.*',
            ]
            for junk in junk_patterns:
                title = re.sub(junk, '', title, flags=re.IGNORECASE)

            title = title.strip()

            if title and year.isdigit() and 1900 <= int(year) <= 2030:
                return title, year

    return None


def extract_metadata_hints(path: str, filename: str) -> dict:
    """Extract additional hints from path/filename."""
    full_text = f"{path} {filename}".upper()

    hints = {
        'resolution': None,
        'criterion': 'CRITERION' in full_text,
        'is_extra': any(x in full_text for x in ['EXTRA', 'BONUS', 'INTERVIEW', 'SAMPLE']),
    }

    # Resolution
    if '2160P' in full_text or '4K' in full_text:
        hints['resolution'] = '4K'
    elif '1080P' in full_text:
        hints['resolution'] = '1080p'
    elif '720P' in full_text:
        hints['resolution'] = '720p'

    return hints


def main():
    """Parse snapshot and extract preliminary metadata."""
    # Load snapshot
    snapshot_path = Path('data/films_snapshot.json')
    if not snapshot_path.exists():
        print(f"Error: Snapshot not found at {snapshot_path}")
        return

    with open(snapshot_path, 'r') as f:
        snapshot = json.load(f)

    print(f"Parsing snapshot from: {snapshot['root_path']}")
    print(f"Timestamp: {snapshot['timestamp']}")

    # Get video files
    video_exts = {'.mkv', '.mp4', '.avi', '.m4v'}
    video_files = [f for f in snapshot['files'] if f['extension'] in video_exts]

    print(f"\nProcessing {len(video_files)} video files...")

    parsed_films = []
    failed_parses = []

    for file_info in video_files:
        # Get parent folder name (likely the movie folder)
        path_parts = file_info['path'].split('/')

        # Try to parse from folder name first
        folder_name = path_parts[-2] if len(path_parts) >= 2 else None
        filename = file_info['filename']

        parsed = None
        if folder_name:
            parsed = parse_title_year(folder_name)

        if not parsed:
            parsed = parse_title_year(filename)

        if parsed:
            title, year = parsed

            # Extract additional hints
            hints = extract_metadata_hints(file_info['path'], filename)

            # Skip if it's extras/samples
            if hints['is_extra']:
                continue

            film_data = {
                'original_path': file_info['path'],
                'original_filename': filename,
                'parsed_title': title,
                'parsed_year': int(year),
                'file_extension': file_info['extension'],
                'file_size_bytes': file_info['size_bytes'],
                'file_modified': file_info['modified'],
                'hints': hints,
                'tmdb_data': None,  # Will be filled in step 2
                'verified': False,   # Will be set after TMDb lookup
            }

            parsed_films.append(film_data)
        else:
            failed_parses.append({
                'path': file_info['path'],
                'filename': filename,
                'reason': 'Could not extract title/year'
            })

    # Save parsed data
    output = {
        'source_snapshot': str(snapshot_path),
        'parsed_timestamp': snapshot['timestamp'],
        'total_video_files': len(video_files),
        'successfully_parsed': len(parsed_films),
        'failed_to_parse': len(failed_parses),
        'films': parsed_films,
        'parse_failures': failed_parses
    }

    output_path = Path('data/01_parsed_films.json')
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2)

    print(f"\n✓ Successfully parsed: {len(parsed_films)} films")
    print(f"✗ Failed to parse: {len(failed_parses)} files")
    print(f"\n✓ Saved to: {output_path}")

    if failed_parses:
        print("\nFailed to parse:")
        for fail in failed_parses[:10]:
            print(f"  - {fail['path']}")
        if len(failed_parses) > 10:
            print(f"  ... and {len(failed_parses) - 10} more")

    print("\nNext step:")
    print("  python scripts/02_tmdb_lookup.py")


if __name__ == "__main__":
    main()
