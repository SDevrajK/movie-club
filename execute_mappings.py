#!/usr/bin/env python3
"""
Simple rename executor that follows explicit mappings.
No complex logic - just reads mapping file and executes renames.
"""

import json
import sys
from pathlib import Path


def main():
    if len(sys.argv) < 2:
        print("Usage: python execute_mappings.py <mappings_file> [--execute]")
        print()
        print("By default, runs in DRY RUN mode")
        print("Use --execute to actually perform renames")
        sys.exit(1)

    mappings_file = sys.argv[1]
    execute = '--execute' in sys.argv
    mount_point = Path("/mnt/films")

    # Load mappings
    with open(mappings_file, 'r') as f:
        data = json.load(f)

    mappings = data['mappings']

    print(f"\nLoaded {len(mappings)} rename operations")

    if not execute:
        print("\n⚠  DRY RUN MODE - No actual changes will be made\n")

    # Check mount exists
    if not mount_point.exists():
        print(f"❌ ERROR: Mount point not found: {mount_point}")
        sys.exit(1)

    executed = 0
    skipped = 0
    errors = []

    print("="*80)

    for i, mapping in enumerate(mappings, 1):
        old_path = mount_point / mapping['old']
        new_path = mount_point / mapping['new']

        # Check source exists
        if not old_path.exists():
            print(f"{i}/{len(mappings)} SKIP (source missing): {mapping['old']}")
            skipped += 1
            continue

        # Check if already renamed
        if new_path.exists() and new_path.samefile(old_path):
            print(f"{i}/{len(mappings)} SKIP (already done): {mapping['old']}")
            skipped += 1
            continue

        # Check target doesn't exist
        if new_path.exists():
            print(f"{i}/{len(mappings)} SKIP (target exists): {mapping['new']}")
            skipped += 1
            continue

        print(f"\n{i}/{len(mappings)}")
        print(f"  OLD: {mapping['old']}")
        print(f"  NEW: {mapping['new']}")

        if execute:
            try:
                # Create target directory
                new_path.parent.mkdir(parents=True, exist_ok=True)

                # Rename/move file
                old_path.rename(new_path)

                executed += 1
                print(f"  ✓ Renamed")

            except Exception as e:
                error_msg = f"Failed to rename {mapping['old']}: {e}"
                errors.append(error_msg)
                print(f"  ❌ ERROR: {e}")
        else:
            executed += 1
            print(f"  → Would rename")

    # Clean up empty directories
    if execute:
        print("\n" + "="*80)
        print("Cleaning up empty directories...")

        # Collect all source directories
        source_dirs = set()
        for mapping in mappings:
            old_path = mount_point / mapping['old']
            if not old_path.exists():
                continue
            source_dirs.add(old_path.parent)

        # Remove empty dirs
        for dir_path in sorted(source_dirs, key=lambda x: -len(str(x))):  # Deepest first
            try:
                if dir_path.exists() and not list(dir_path.iterdir()):
                    print(f"  Removing empty: {dir_path.relative_to(mount_point)}")
                    dir_path.rmdir()
            except Exception as e:
                print(f"  Warning: Could not remove {dir_path}: {e}")

    # Summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    print(f"Total operations: {len(mappings)}")
    print(f"Executed: {executed}")
    print(f"Skipped: {skipped}")

    if errors:
        print(f"\n⚠  Errors: {len(errors)}")
        for err in errors[:10]:
            print(f"  - {err}")
        if len(errors) > 10:
            print(f"  ... and {len(errors) - 10} more")

    if not execute:
        print("\n✓ Dry run complete")
        print("\nTo execute for real:")
        print(f"  python execute_mappings.py {mappings_file} --execute")
    else:
        print("\n✓ Rename operations complete!")


if __name__ == "__main__":
    main()
