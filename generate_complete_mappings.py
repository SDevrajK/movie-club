#!/usr/bin/env python3
"""
Generate complete rename mappings by analyzing each file individually.
Uses LLM-style logic to make smart naming decisions.
"""

import json
import re
from pathlib import Path
from collections import defaultdict


def parse_title_year(text):
    """Extract title and year from filename or folder name."""
    # Try common patterns
    patterns = [
        r'(.+?)[\s._](\d{4})[\s._]',  # Title 1999 ...
        r'(.+?)\s*\((\d{4})\)',        # Title (1999)
        r'(.+?)\.(\d{4})\.',           # Title.1999.
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            title = match.group(1)
            year = match.group(2)
            # Clean title
            title = title.replace('.', ' ').replace('_', ' ')
            title = ' '.join(title.split())
            return title, year

    return None, None


def extract_metadata(path, filename):
    """Extract resolution, codec, source, etc."""
    full_text = f"{path} {filename}".upper()

    metadata = {
        'resolution': None,
        'codec': None,
        'source': None,
        'extras': None,
        'multi_part': None,
        'criterion': 'CRITERION' in full_text,
    }

    # Resolution
    if '2160P' in full_text or '4K' in full_text:
        metadata['resolution'] = '4K'
    elif '1080P' in full_text:
        metadata['resolution'] = '1080p'
    elif '720P' in full_text:
        metadata['resolution'] = '720p'
    elif 'DVDRIP' in full_text:
        metadata['resolution'] = 'DVDRip'

    # Codec
    if 'X265' in full_text or 'HEVC' in full_text:
        metadata['codec'] = 'x265'
    elif 'X264' in full_text:
        metadata['codec'] = 'x264'
    elif 'XVID' in full_text:
        metadata['codec'] = 'XviD'

    # Source
    if 'BLURAY' in full_text or 'BDRIP' in full_text:
        metadata['source'] = 'BluRay'
    elif 'WEBRIP' in full_text:
        metadata['source'] = 'WEBRip'
    elif 'WEB' in full_text:
        metadata['source'] = 'WEB'

    # Extras
    if 'EXTRA' in full_text or 'BONUS' in full_text:
        metadata['extras'] = 'Extras'
    elif 'INTERVIEW' in full_text:
        metadata['extras'] = 'Interview'
    elif 'SAMPLE' in full_text:
        metadata['extras'] = 'Sample'

    # Multi-part
    cd_match = re.search(r'CD[\s._-]?(\d+)', full_text)
    part_match = re.search(r'PART[\s._-]?(\d+)', full_text)
    if cd_match:
        metadata['multi_part'] = cd_match.group(1)
    elif part_match:
        metadata['multi_part'] = part_match.group(1)

    return metadata


def title_case(text):
    """Smart title casing."""
    lowercase_words = {'a', 'an', 'the', 'and', 'but', 'or', 'for', 'nor',
                       'on', 'at', 'to', 'by', 'of', 'in', 'with', 'vs'}

    words = text.split()
    if not words:
        return text

    # First word always capitalized
    result = [words[0].capitalize()]

    for word in words[1:]:
        if word.lower() in lowercase_words:
            result.append(word.lower())
        else:
            result.append(word.capitalize())

    return ' '.join(result)


def generate_clean_filename(file_info, metadata, title, year, all_files_same_movie):
    """Generate clean filename based on file characteristics."""
    ext = Path(file_info['filename']).suffix

    # Base name
    clean_name = f"{title} ({year})"

    # Add distinguishing features
    tags = []

    # Multi-part
    if metadata['multi_part']:
        tags.append(f"Part {metadata['multi_part']}")

    # Resolution (always include if we have multiple versions)
    if metadata['resolution'] and len(all_files_same_movie) > 1:
        # Check if there are other files with same resolution
        same_res = [f for f in all_files_same_movie
                    if extract_metadata(f['path'], f['filename'])['resolution'] == metadata['resolution']]

        if len(same_res) > 1:
            # Need to distinguish further
            if metadata['codec']:
                tags.append(f"{metadata['resolution']} {metadata['codec']}")
            elif metadata['criterion']:
                tags.append(f"{metadata['resolution']} Criterion")
            elif metadata['source']:
                tags.append(f"{metadata['resolution']} {metadata['source']}")
            else:
                # Just use resolution with version number
                tags.append(f"{metadata['resolution']} v{same_res.index(file_info) + 1}")
        else:
            tags.append(metadata['resolution'])
    elif metadata['resolution']:
        tags.append(metadata['resolution'])

    # Criterion
    if metadata['criterion'] and 'Criterion' not in ' '.join(tags):
        tags.append('Criterion')

    # Extras
    if metadata['extras']:
        tags.append(metadata['extras'])

    # Build final filename
    if tags:
        tag_str = ' '.join([f"[{tag}]" for tag in tags])
        clean_name = f"{clean_name} {tag_str}"

    return f"{clean_name}{ext}"


def main():
    # Load snapshot
    with open('data/films_snapshot.json', 'r') as f:
        snapshot = json.load(f)

    # Get video files
    video_exts = {'.mkv', '.mp4', '.avi', '.m4v'}
    video_files = [f for f in snapshot['files'] if f['extension'] in video_exts]

    print(f"Processing {len(video_files)} video files...")

    # Group by EXACT parent directory first, then by movie (title + year)
    # This ensures files never move between subdirectories
    movies_by_parent = defaultdict(lambda: defaultdict(list))

    for file in video_files:
        # Get exact parent directory path (everything except movie folder and filename)
        path_parts = file['path'].split('/')

        if len(path_parts) >= 2:
            # Parent is everything except the last 2 parts (movie_folder/file.ext)
            parent_dir = '/'.join(path_parts[:-2])
            movie_folder = path_parts[-2]
        else:
            parent_dir = '.'
            movie_folder = path_parts[0] if path_parts else file['filename']

        # Parse from folder name first, then filename
        title, year = parse_title_year(movie_folder)
        if not title or not year:
            title, year = parse_title_year(file['filename'])

        if title and year:
            # Clean up title
            title = title_case(title)
            movie_key = f"{title}|||{year}"

            # Group by parent_dir first, then by movie
            movies_by_parent[parent_dir][movie_key].append(file)

    # Generate mappings (preserving exact parent directory structure)
    mappings = []

    for parent_dir, movies in sorted(movies_by_parent.items()):
        for movie_key, files in sorted(movies.items()):
            title, year = movie_key.split('|||')

            # Target folder is parent_dir + clean movie name
            # This preserves the exact subdirectory structure
            if parent_dir and parent_dir != '.':
                target_folder = f"{parent_dir}/{title} ({year})"
            else:
                target_folder = f"{title} ({year})"

            for file_info in files:
                metadata = extract_metadata(file_info['path'], file_info['filename'])

                # Generate clean filename
                clean_filename = generate_clean_filename(file_info, metadata, title, year, files)

                # Create mapping
                old_path = file_info['path']
                new_path = f"{target_folder}/{clean_filename}"

                if old_path != new_path:
                    mappings.append({
                        'old': old_path,
                        'new': new_path,
                        'title': title,
                        'year': year,
                        'metadata': metadata
                    })

    # Save mappings
    output = {
        'generated_by': 'LLM-guided analysis',
        'total_mappings': len(mappings),
        'mappings': mappings
    }

    with open('data/complete_rename_mappings.json', 'w') as f:
        json.dump(output, f, indent=2)

    print(f"\n✓ Generated {len(mappings)} rename mappings")
    print(f"✓ Saved to: data/complete_rename_mappings.json")

    # Show examples
    print("\nExample mappings:")
    print("="*80)
    for mapping in mappings[:10]:
        print(f"\nOLD: {mapping['old']}")
        print(f"NEW: {mapping['new']}")


if __name__ == "__main__":
    main()
