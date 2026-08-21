# TMDb Metadata Enrichment Plan

**Status**: Deferred (pending architecture redesign)
**Created**: 2026-01-27

## Overview

Plan for enriching Movie Club film metadata using The Movie Database (TMDb) API.

## TMDb Integration Architecture

### API Client Design

```python
# src/movie_club/tmdb_client.py

class TMDbClient:
    """TMDb API client for film metadata enrichment."""

    def search_by_title(self, title: str, year: Optional[int]) -> List[Dict]:
        """Search TMDb by title and optional year."""

    def find_by_imdb_id(self, imdb_id: str) -> Optional[Dict]:
        """Find film by IMDb ID (exact match)."""

    def get_movie_details(self, tmdb_id: int) -> Dict:
        """Fetch full movie details."""

class TMDbEnricher:
    """High-level enrichment orchestrator."""

    def enrich_film(self, film_id: int, interactive: bool) -> Dict:
        """Enrich a single film from TMDb."""

    def enrich_all(self, filters: Dict, skip_existing: bool) -> Dict:
        """Batch enrich multiple films."""
```

### Enrichment Workflow

1. **Search Strategy**:
   - If film has IMDb ID → use TMDb find (exact match)
   - Else → search by title + year
   - If multiple matches → user disambiguation (or auto-select in batch)

2. **Metadata Fetched**:
   - Plot summary → `films.plot_summary`
   - TMDb ID → `films.tmdb_id`
   - Rating (0-10 scale) → `films.rating`
   - Genres → `keywords` table
   - Poster URL → `films.poster_path`
   - Release date → fill missing years

3. **Rate Limiting**:
   - TMDb allows 50 requests/second
   - Add 100ms delay between requests for safety
   - 378 films = ~38 seconds total

### CLI Commands

```bash
# One-time setup
movie config set tmdb.api_key YOUR_API_KEY

# Enrich single film (interactive disambiguation)
movie enrich 123

# Batch enrich all films
movie enrich --all --auto

# Only films missing plot
movie enrich --all --missing-plot

# Overwrite existing metadata
movie enrich 123 --overwrite
```

### Dependencies

```toml
# pyproject.toml
dependencies = [
    "tmdbsimple>=2.9.1",  # TMDb API client
]
```

**TMDb API Key Setup**:
1. Register at [themoviedb.org](https://www.themoviedb.org/)
2. Go to Settings → API → Request API Key
3. Choose "Developer" (free tier)
4. Receive key instantly
5. Set in config: `movie config set tmdb.api_key YOUR_KEY`

### Error Handling

- API key invalid → clear error message
- Network timeout → retry with exponential backoff (3 attempts)
- 404 Not Found → skip film, log to console
- Rate limit exceeded → pause for 1 second, retry
- Multiple matches → interactive disambiguation or auto-select

### Implementation Files

**New Files**:
- `src/movie_club/tmdb_client.py` - TMDb API integration

**Modified Files**:
- `src/movie_club/cli.py` - Add `enrich` command
- `src/movie_club/database.py` - Add `update_film_from_tmdb()` method
- `pyproject.toml` - Add tmdbsimple dependency
- `configs/config.yaml` - Already has `tmdb.api_key` field

### Testing

```bash
# Test single film enrichment
movie enrich 1

# Dry-run batch
movie enrich --all --dry-run

# Verify enrichment
sqlite3 data/films.db "SELECT COUNT(*) FROM films WHERE plot_summary IS NOT NULL;"
# Expected: ~370+ films
```

### Expected Results

- **118 films missing year** → enriched from TMDb
- **0 films with plot** → 370+ with plot summaries
- **Rich metadata** for search and filtering
- **Foundation** for natural-language film suggestions

## TMDb API Reference

### Search Movie
```python
import tmdbsimple as tmdb
tmdb.API_KEY = 'your_key'

search = tmdb.Search()
response = search.movie(query='The Matrix', year=1999)

for movie in response['results']:
    print(movie['title'], movie['id'])
```

### Get Movie Details
```python
movie = tmdb.Movies(603)  # TMDb ID
response = movie.info(append_to_response='credits,keywords,external_ids')

# Available fields:
# - title, original_title, original_language
# - release_date, runtime
# - overview (plot), tagline
# - poster_path, backdrop_path
# - vote_average, vote_count
# - genres, keywords
# - credits (cast/crew)
```

### Find by IMDb ID
```python
find = tmdb.Find('tt0133093')  # The Matrix
response = find.info(external_source='imdb_id')

if response['movie_results']:
    movie_data = response['movie_results'][0]
```

## Notes

- TMDb uses same 0-10 rating scale as Movie Club
- Free tier has very generous rate limits (50 req/sec)
- Poster paths need CDN prefix: `https://image.tmdb.org/t/p/w500{poster_path}`
- Attribution required: "Data provided by TMDb"

---

**Status**: Plan complete, implementation deferred pending architecture redesign
