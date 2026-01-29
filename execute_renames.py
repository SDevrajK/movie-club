#!/usr/bin/env python3
"""
Execute rename operations on films via SSHFS mount.

This script reads a rename plan and executes the operations through the SSHFS mount.
Includes safety checks, duplicate detection, and dry-run mode.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Set
from collections import defaultdict
import shutil


class RenameExecutor:
    """Executes rename operations with safety checks."""

    def __init__(self, plan_path: str, mount_point: str = "/mnt/films"):
        """Load rename plan."""
        with open(plan_path, 'r') as f:
            self.plan = json.load(f)

        self.mount_point = Path(mount_point)
        self.executed = 0
        self.skipped = 0
        self.errors = []

    def check_file_conflicts(self) -> List[str]:
        """Check for file operations that would overwrite existing files."""
        conflicts = []

        file_ops = [op for op in self.plan['operations'] if not op['is_directory']]
        target_files = defaultdict(list)

        for op in file_ops:
            target_files[op['new_path']].append(op['old_path'])

        for target, sources in target_files.items():
            if len(sources) > 1:
                conflicts.append(f"Multiple files targeting: {target}")
                for src in sources:
                    conflicts.append(f"  ← {src}")

        return conflicts

    def execute_renames(self, dry_run: bool = True):
        """Execute all rename operations."""
        # Check for file conflicts
        conflicts = self.check_file_conflicts()

        if conflicts:
            print("\n" + "="*80)
            print("ERROR: File conflicts detected!")
            print("="*80)
            for conflict in conflicts[:20]:
                print(conflict)
            if len(conflicts) > 20:
                print(f"... and {len(conflicts) - 20} more conflicts")
            print("\n❌ Cannot proceed with conflicting operations")
            sys.exit(1)

        # Check mount point exists
        if not self.mount_point.exists():
            print(f"\n❌ ERROR: Mount point does not exist: {self.mount_point}")
            print("   Make sure /mnt/films is mounted via SSHFS")
            sys.exit(1)

        print("\n" + "="*80)
        if dry_run:
            print("DRY RUN MODE - No changes will be made")
        else:
            print("EXECUTING RENAMES - Files will be modified!")
        print("="*80)

        # Process file operations first, then clean up empty directories
        file_ops = [op for op in self.plan['operations'] if not op['is_directory']]
        dir_ops = [op for op in self.plan['operations'] if op['is_directory']]

        total = len(self.plan['operations'])
        processed_folders = set()

        # Process file moves/renames
        print(f"\n--- Processing {len(file_ops)} file operations ---\n")

        for i, op in enumerate(file_ops, 1):
            old_full_path = self.mount_point / op['old_path']
            new_full_path = self.mount_point / op['new_path']

            # Track source folder for cleanup
            source_folder = old_full_path.parent

            # Check source exists
            if not old_full_path.exists():
                print(f"{i}/{len(file_ops)} [FILE] SKIP (source missing): {op['old_path']}")
                self.skipped += 1
                continue

            # For files, if target exists with same name, it's an error
            if new_full_path.exists() and new_full_path.samefile(old_full_path) is False:
                print(f"{i}/{len(file_ops)} [FILE] SKIP (target exists): {op['new_path']}")
                self.skipped += 1
                continue

            # For merged folders, target directory might not exist yet
            target_dir = new_full_path.parent

            print(f"{i}/{len(file_ops)} [FILE]")
            print(f"  OLD: {op['old_path']}")
            print(f"  NEW: {op['new_path']}")

            if not dry_run:
                try:
                    # Create target directory if it doesn't exist
                    target_dir.mkdir(parents=True, exist_ok=True)

                    # Move/rename file
                    old_full_path.rename(new_full_path)

                    processed_folders.add(source_folder)
                    self.executed += 1
                    print(f"  ✓ Moved")

                except Exception as e:
                    error_msg = f"Failed to move {op['old_path']}: {e}"
                    self.errors.append(error_msg)
                    print(f"  ❌ ERROR: {e}")
            else:
                self.executed += 1
                print(f"  → Would move")

        # Clean up empty source directories
        if not dry_run and processed_folders:
            print(f"\n--- Cleaning up empty source directories ---\n")
            for folder in processed_folders:
                try:
                    if folder.exists() and not list(folder.iterdir()):
                        print(f"  Removing empty: {folder.relative_to(self.mount_point)}")
                        folder.rmdir()
                except Exception as e:
                    print(f"  Warning: Could not remove {folder}: {e}")

        # Process remaining directory renames (non-merged folders)
        if dir_ops:
            print(f"\n--- Processing {len(dir_ops)} directory operations ---\n")

            for i, op in enumerate(dir_ops, 1):
                old_full_path = self.mount_point / op['old_path']
                new_full_path = self.mount_point / op['new_path']

                # Check source exists
                if not old_full_path.exists():
                    print(f"{i}/{len(dir_ops)} [DIR] SKIP (source missing): {op['old_path']}")
                    self.skipped += 1
                    continue

                # Check target doesn't exist
                if new_full_path.exists():
                    print(f"{i}/{len(dir_ops)} [DIR] SKIP (target exists): {op['new_path']}")
                    self.skipped += 1
                    continue

                print(f"{i}/{len(dir_ops)} [DIR]")
                print(f"  OLD: {op['old_path']}")
                print(f"  NEW: {op['new_path']}")

                if not dry_run:
                    try:
                        # Rename directory
                        old_full_path.rename(new_full_path)

                        self.executed += 1
                        print(f"  ✓ Renamed")

                    except Exception as e:
                        error_msg = f"Failed to rename {op['old_path']}: {e}"
                        self.errors.append(error_msg)
                        print(f"  ❌ ERROR: {e}")
                else:
                    self.executed += 1
                    print(f"  → Would rename")

        # Print summary
        print("\n" + "="*80)
        print("EXECUTION SUMMARY")
        print("="*80)
        print(f"Total operations: {total}")
        print(f"Executed: {self.executed}")
        print(f"Skipped: {self.skipped}")

        if self.errors:
            print(f"\n⚠ Errors: {len(self.errors)}")
            for err in self.errors[:10]:
                print(f"  - {err}")
            if len(self.errors) > 10:
                print(f"  ... and {len(self.errors) - 10} more errors")

        if dry_run:
            print("\n✓ Dry run complete - no changes made")
            print("\nTo execute for real, run:")
            print("  python execute_renames.py <plan_file> --execute")
        else:
            print("\n✓ Rename operations complete!")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python execute_renames.py <rename_plan.json> [--execute]")
        print()
        print("By default, runs in DRY RUN mode (no changes made)")
        print("Use --execute flag to actually perform renames")
        print()
        print("Example:")
        print("  python execute_renames.py data/rename_plan.json           # Dry run")
        print("  python execute_renames.py data/rename_plan.json --execute # Real execution")
        sys.exit(1)

    plan_file = sys.argv[1]
    execute = '--execute' in sys.argv

    if not Path(plan_file).exists():
        print(f"Error: Plan file not found: {plan_file}")
        sys.exit(1)

    executor = RenameExecutor(plan_file)

    if not execute:
        print("\n⚠  DRY RUN MODE - No actual changes will be made")
        print("   Review the operations below, then run with --execute to apply changes\n")

    executor.execute_renames(dry_run=not execute)


if __name__ == "__main__":
    main()
