#!/usr/bin/env python3
"""
Step 3: Batch import enriched films into database.
Only imports films that have verified TMDb data.
"""

import json
import sys
from pathlib import Path
from datetime import datetime


def main():
    """Import enriched films into database."""
    # Load enriched data
    enriched_path = Path('data/02_tmdb_enriched.json')
    if not enriched_path.exists():
        print(f"Error: Run 02_tmdb_lookup.py first")
        sys.exit(1)

    with open(enriched_path, 'r') as f:
        data = json.load(f)

    films = data['films']

    # Filter to only verified films
    verified_films = [f for f in films if f.get('verified')]
    unverified_films = [f for f in films if not f.get('verified')]

    print(f"Total films: {len(films)}")
    print(f"Verified (ready to import): {len(verified_films)}")
    print(f"Unverified (will skip): {len(unverified_films)}")

    if not verified_films:
        print("\n❌ No verified films to import!")
        print("Run 02_tmdb_lookup.py to fetch metadata first")
        sys.exit(1)

    print(f"\nImporting {len(verified_films)} films...")

    # Import movie_club modules
    sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

    from movie_club.database import Database
    from movie_club.models import FilmCreate, Language, Country, Keyword, Subtitle

    # Initialize database
    db_path = Path('data/films.db')
    db = Database(str(db_path))

    imported = 0
    errors = []

    for i, film in enumerate(verified_films, 1):
        tmdb = film['tmdb_data']

        print(f"{i}/{len(verified_films)} {tmdb['title']} ({tmdb['year']})")

        try:
            # Build FilmCreate object
            film_data = FilmCreate(
                title=tmdb['title'],
                original_title=tmdb.get('original_title'),
                year=tmdb['year'],
                runtime=tmdb.get('runtime'),
                imdb_id=tmdb.get('imdb_id'),
                description=tmdb.get('overview'),
                director=tmdb.get('director'),
                rating=tmdb.get('rating'),

                # File info
                file_path=film['original_path'],
                file_size_bytes=film['file_size_bytes'],

                # Metadata
                languages=[Language(code=lang) for lang in tmdb.get('languages', [])],
                countries=[Country(code=country) for country in tmdb.get('countries', [])],
                keywords=[Keyword(name=kw) for kw in tmdb.get('keywords', [])]
            )

            # Add to database
            film_id = db.add_film(film_data)

            if film_id:
                print(f"  ✓ Imported (ID: {film_id})")
                imported += 1
            else:
                print(f"  ✗ Failed to import")
                errors.append(f"{tmdb['title']} ({tmdb['year']}): Import failed")

        except Exception as e:
            print(f"  ❌ Error: {e}")
            errors.append(f"{tmdb['title']} ({tmdb['year']}): {e}")

    # Summary
    print(f"\n{'='*60}")
    print(f"✓ Successfully imported: {imported}/{len(verified_films)}")

    if errors:
        print(f"\n⚠ Errors encountered: {len(errors)}")
        for err in errors[:10]:
            print(f"  - {err}")
        if len(errors) > 10:
            print(f"  ... and {len(errors) - 10} more")

    print("\n✓ Import complete!")
    print("\nNext steps:")
    print("  movie list --limit 10")
    print("  movie stats")


if __name__ == "__main__":
    main()
