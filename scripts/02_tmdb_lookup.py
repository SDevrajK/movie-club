#!/usr/bin/env python3
"""
Step 2: Look up films on TMDb and fetch complete metadata.
Enriches the parsed films with official data.
"""

import json
import sys
from pathlib import Path
from typing import Optional
import requests
from time import sleep


class TMDbClient:
    """Simple TMDb API client."""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.themoviedb.org/3"
        self.session = requests.Session()

    def search_movie(self, title: str, year: Optional[int] = None) -> Optional[dict]:
        """Search for a movie by title and year."""
        params = {
            'api_key': self.api_key,
            'query': title,
            'language': 'en-US'
        }

        if year:
            params['year'] = year

        try:
            response = self.session.get(
                f"{self.base_url}/search/movie",
                params=params,
                timeout=10
            )
            response.raise_for_status()

            data = response.json()
            results = data.get('results', [])

            if results:
                # Return the first (most relevant) result
                return results[0]

            return None

        except Exception as e:
            print(f"  ⚠ Search error: {e}")
            return None

    def get_movie_details(self, movie_id: int) -> Optional[dict]:
        """Get detailed information about a movie."""
        params = {
            'api_key': self.api_key,
            'language': 'en-US',
            'append_to_response': 'credits,keywords'
        }

        try:
            response = self.session.get(
                f"{self.base_url}/movie/{movie_id}",
                params=params,
                timeout=10
            )
            response.raise_for_status()

            return response.json()

        except Exception as e:
            print(f"  ⚠ Details error: {e}")
            return None


def extract_metadata(tmdb_data: dict) -> dict:
    """Extract relevant metadata from TMDb response."""
    # Get primary language and countries
    languages = []
    if tmdb_data.get('spoken_languages'):
        languages = [lang['iso_639_1'] for lang in tmdb_data['spoken_languages']]

    countries = []
    if tmdb_data.get('production_countries'):
        countries = [country['iso_3166_1'] for country in tmdb_data['production_countries']]

    # Get keywords
    keywords = []
    if tmdb_data.get('keywords', {}).get('keywords'):
        keywords = [kw['name'] for kw in tmdb_data['keywords']['keywords']]

    # Get director
    director = None
    if tmdb_data.get('credits', {}).get('crew'):
        directors = [person['name'] for person in tmdb_data['credits']['crew']
                    if person['job'] == 'Director']
        director = directors[0] if directors else None

    return {
        'tmdb_id': tmdb_data.get('id'),
        'imdb_id': tmdb_data.get('imdb_id'),
        'title': tmdb_data.get('title'),
        'original_title': tmdb_data.get('original_title'),
        'year': int(tmdb_data.get('release_date', '')[:4]) if tmdb_data.get('release_date') else None,
        'overview': tmdb_data.get('overview'),
        'runtime': tmdb_data.get('runtime'),
        'rating': tmdb_data.get('vote_average'),
        'languages': languages,
        'countries': countries,
        'genres': [genre['name'] for genre in tmdb_data.get('genres', [])],
        'keywords': keywords[:10],  # Limit to 10 keywords
        'director': director,
        'poster_path': tmdb_data.get('poster_path'),
    }


def main():
    """Look up parsed films on TMDb."""
    # Load parsed films
    parsed_path = Path('data/01_parsed_films.json')
    if not parsed_path.exists():
        print(f"Error: Run 01_parse_snapshot.py first")
        sys.exit(1)

    with open(parsed_path, 'r') as f:
        data = json.load(f)

    films = data['films']

    print(f"Looking up {len(films)} films on TMDb...")

    # Check for API key
    import yaml
    config_path = Path('configs/config.yaml')
    if config_path.exists():
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
            api_key = config.get('tmdb', {}).get('api_key')
    else:
        api_key = None

    if not api_key:
        print("\n❌ ERROR: TMDb API key not configured!")
        print("\nTo get an API key:")
        print("  1. Sign up at https://www.themoviedb.org/")
        print("  2. Go to Settings → API")
        print("  3. Request an API key")
        print("  4. Add to configs/config.yaml under tmdb.api_key")
        sys.exit(1)

    client = TMDbClient(api_key)

    # Process each film
    matched = 0
    failed = 0

    for i, film in enumerate(films, 1):
        title = film['parsed_title']
        year = film['parsed_year']

        print(f"\n{i}/{len(films)} {title} ({year})")

        # Search TMDb
        search_result = client.search_movie(title, year)

        if search_result:
            # Get detailed info
            movie_id = search_result['id']
            details = client.get_movie_details(movie_id)

            if details:
                # Extract clean metadata
                metadata = extract_metadata(details)

                # Update film data
                film['tmdb_data'] = metadata
                film['verified'] = True

                print(f"  ✓ Matched: {metadata['title']} ({metadata['year']})")
                matched += 1
            else:
                print(f"  ✗ Failed to get details")
                failed += 1
        else:
            print(f"  ✗ No match found")
            failed += 1

        # Rate limiting (40 requests per 10 seconds)
        if i % 40 == 0:
            print("  ... rate limit pause ...")
            sleep(10)
        else:
            sleep(0.25)

    # Save enriched data
    output_path = Path('data/02_tmdb_enriched.json')
    with open(output_path, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"\n{'='*60}")
    print(f"✓ Successfully matched: {matched}/{len(films)}")
    print(f"✗ Failed to match: {failed}/{len(films)}")
    print(f"\n✓ Saved to: {output_path}")

    print("\nNext step:")
    print("  Review data/02_tmdb_enriched.json")
    print("  Fix any mismatches manually")
    print("  Then run: python scripts/03_batch_import.py")


if __name__ == "__main__":
    main()
