# Film Import Pipeline

Clean, methodical workflow for importing films from snapshot into database with complete metadata.

## Overview

Instead of renaming files on the filesystem, this pipeline:
1. Parses messy filenames to extract title/year
2. Looks up complete metadata on TMDb
3. Creates a clean metadata file for review
4. Batch imports into database

**Result:** Clean database with perfect metadata, messy filenames don't matter!

## Prerequisites

### 1. Get TMDb API Key

1. Sign up at https://www.themoviedb.org/
2. Go to Settings → API
3. Request an API key (free for non-commercial use)
4. Add to `configs/config.yaml`:

```yaml
tmdb:
  api_key: your_api_key_here
  language: en-US
```

### 2. Install dependencies

```bash
pip install pyyaml requests
```

## Pipeline Steps

### Step 0: Clear Database (Optional)

Start fresh by deleting existing database:

```bash
python scripts/00_clear_database.py
```

### Step 1: Parse Snapshot

Extract title/year from filenames:

```bash
python scripts/01_parse_snapshot.py
```

**Output:** `data/01_parsed_films.json`
- Parses ~761 video files
- Extracts title and year from messy filenames
- Filters out extras/samples
- Shows parse failures for review

### Step 2: TMDb Lookup

Fetch complete metadata from TMDb:

```bash
python scripts/02_tmdb_lookup.py
```

**Output:** `data/02_tmdb_enriched.json`
- Searches TMDb for each film
- Fetches: title, year, languages, countries, description, rating, keywords, director
- Respects TMDb rate limits (40 requests per 10 seconds)
- Takes ~5-10 minutes for 700 films

### Step 3: Review & Fix (Manual)

Open `data/02_tmdb_enriched.json` and review:
- Check films where `verified: false` (no TMDb match)
- Fix any mismatched titles/years
- You can manually edit the JSON to correct errors

### Step 4: Batch Import

Import verified films into database:

```bash
python scripts/03_batch_import.py
```

**Output:** Updates `data/films.db`
- Imports only films with `verified: true`
- Creates proper database relations (languages, countries, keywords)
- Shows import progress and errors

## Verify Import

Check your database:

```bash
# List films
movie list --limit 10

# Show statistics
movie stats

# Search
movie list --search "tokyo"
```

## Advantages

✅ **Safe:** No filesystem operations, easy to rollback
✅ **Complete:** Full metadata from TMDb (languages, countries, descriptions, ratings)
✅ **Reviewable:** You can inspect and fix data before import
✅ **Iterative:** Can re-run steps if needed
✅ **Clean UI:** Movie-club CLI shows clean data regardless of messy filenames

## Troubleshooting

**Parse failures:**
- Check `data/01_parsed_films.json` → `parse_failures`
- These are files where title/year couldn't be extracted
- Usually extras, samples, or badly named files

**TMDb lookup failures:**
- Check `data/02_tmdb_enriched.json` for films with `verified: false`
- Common causes: typos in titles, foreign titles, very obscure films
- Manually edit the `parsed_title` and re-run step 2

**Import errors:**
- Check error messages - usually duplicate titles or missing required fields
- Fix in `data/02_tmdb_enriched.json` and re-run step 3

## File Paths

The database stores the original file path from the snapshot:
- `original_path`: e.g., `American film/City.Lights.1931.mkv`

When you access films through the SSHFS mount at `/mnt/films/`, the CLI will construct the full path:
- `/mnt/films/American film/City.Lights.1931.mkv`

The messy filename is just an implementation detail - users see clean titles in the CLI!
