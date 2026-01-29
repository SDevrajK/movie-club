#!/usr/bin/env python3
"""
Step 0: Clear the database and start fresh.
WARNING: This deletes all film data!
"""

import sys
from pathlib import Path


def main():
    """Clear the database."""
    db_path = Path('data/films.db')

    if not db_path.exists():
        print("Database doesn't exist - nothing to clear")
        return

    # Confirm with user
    print("⚠️  WARNING: This will delete ALL film data from the database!")
    print(f"   Database: {db_path}")
    print()

    response = input("Type 'DELETE' to confirm: ")

    if response.strip() != 'DELETE':
        print("Cancelled.")
        return

    # Delete database file
    db_path.unlink()
    print(f"\n✓ Database deleted: {db_path}")

    print("\nNext step:")
    print("  python scripts/01_parse_snapshot.py")


if __name__ == "__main__":
    main()
