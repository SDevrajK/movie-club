# Movie Club - Architecture

## System Design

Movie Club is a **CLI-based personal film library management system** with three core layers:

1. **CLI Layer** (Typer) — User interface with commands for CRUD, search, filtering, configuration
2. **Database Layer** (SQLite) — Film metadata, user preferences, watch history
3. **External Storage** — Movie files on external Windows drive (accessed via snapshots from WSL)

**Key Design Choice**: Hybrid approach separates metadata (in WSL-accessible SQLite) from film files (on Windows external drive). This solves the WSL/USB drive access problem while keeping development efficient.

## Data Model

### Core Entities

**Films** (Primary)
- `id`, `title`, `imdb_id`, `tmdb_id`, `original_language_id`
- `release_date`, `rating` (0-10 user rating), `plot_summary`
- `poster_path`, `file_path`, `added_date`
- Relations: Many languages, many countries, many keywords, one user_data, many subtitles

**UserData** (1:1 with Film)
- `film_id`, `user_rating` (0-10), `watch_status` (unwatched|watching|watched)
- `watch_date`, `personal_notes`, `added_date`, `last_updated`
- Tracks personal engagement with each film

**Keywords** (Reference + M:M)
- Genre, theme, mood, topic tags (e.g., "Sci-Fi", "Thriller", "Immigration", "slow-cinema")
- Bridge table: `film_keywords` (film_id, keyword_id)

**Languages, Countries** (Reference + M:M)
- ISO 639-1 (languages: en, fr, ja) and ISO 3166-1 (countries: US, FR, JP)
- Bridge tables: `film_languages`, `film_countries`
- Enables filtering by language/country and detecting non-English films

**Subtitles** (1:M with Film)
- `film_id`, `language_id`, `file_path`, `source` (local|opensubtitles)
- `opensubtitles_id`, `opensubtitles_hash` (for future sync)
- `added_date`
- Supports multi-language subtitles per film

### Entity Relationships

```
┌──────────────────────────────────┐
│ films (Core Entity)              │
│ - id (PK)                        │
│ - title, release_date, rating    │
│ - imdb_id, tmdb_id               │
│ - plot_summary, poster_path      │
│ - file_path, added_date          │
└──────────────────────────────────┘
    ↓ (1:1)                  ↓ (1:M)
┌──────────────┐      ┌─────────────────────┐
│ user_data    │      │ subtitles           │
│ - watch_status       │ - language_id       │
│ - user_rating        │ - file_path         │
│ - notes              │ - source            │
└──────────────┘      └─────────────────────┘

    ↓ (M:M)                  ↓ (M:M)
┌──────────────────────┐  ┌──────────────────────┐
│ film_languages       │  │ film_countries       │
│ (bridge table)       │  │ (bridge table)       │
└──────────────────────┘  └──────────────────────┘
    ↓                          ↓
┌──────────────────────┐  ┌──────────────────────┐
│ languages (Ref)      │  │ countries (Ref)      │
│ - id, code (en, fr)  │  │ - id, code (US, FR)  │
└──────────────────────┘  └──────────────────────┘

    ↓ (M:M)
┌──────────────────────┐
│ film_keywords        │
│ (bridge table)       │
└──────────────────────┘
    ↓
┌──────────────────────┐
│ keywords (Ref)       │
│ - id, tag            │
│ - category           │
└──────────────────────┘
```

## Architecture Layers

### 1. CLI Layer (`cli.py`)
- **Framework**: Typer (Python CLI framework)
- **Responsibilities**: Parse commands, validate input, format output, manage user interaction
- **Commands Implemented** (13 total):
  - CRUD: `add`, `show`, `update`, `delete`
  - Discovery: `list` (with filters/sorting), `stats`, `suggest` (planned)
  - Management: `watch` (mark watched), `config`
  - Import: `snapshot`, `analyze-snapshot`, `import-snapshot`, `cleanup-snapshot`, `process`
- **Dependencies**: Uses Config, Database, Formatters, Validators

### 2. Database Layer (`database.py`)
- **Framework**: SQLite 3 with Pydantic ORM-like patterns
- **Responsibilities**: Schema management, CRUD operations, query execution, transaction management
- **Key Methods**:
  - `init_db()` — Create schema with all 8 tables
  - `add_film()` — Add with full relations (languages, countries, keywords)
  - `get_film()` — Retrieve with all nested relations loaded
  - `get_all_films()` — Query with filtering, sorting, pagination
  - `update_film()`, `delete_film()`, `add_subtitle()`, etc.
- **Features**: Foreign key enforcement, cascade delete, connection pooling via context manager

### 3. Data Models Layer (`models.py`)
- **Framework**: Pydantic v2 with validators
- **Responsibilities**: Type validation, data shape enforcement, nested relation handling
- **Models**:
  - `Film` — Complete film entity with nested relations
  - `FilmCreate` — Form for adding films (no auto-fields)
  - `UserData` — Watch status and personal ratings
  - `Keyword`, `Language`, `Country`, `Subtitle` — Reference/supporting entities
- **Features**: Field validators (IMDb ID format, rating ranges 0-10, ISO codes)

### 4. Configuration Layer (`config.py`)
- **Framework**: Pydantic + YAML
- **Responsibilities**: Load/validate configuration, provide defaults, support overrides
- **Smart Path Resolution**:
  1. Environment variable: `MOVIECLUB_HOME`
  2. Search upward for `pyproject.toml`
  3. Fall back to package installation directory
- **Config Sections**:
  - `database` — Path, auto_init flag
  - `storage` — External drive paths, subdirectories
  - `display` — Terminal colors, table width, etc.
  - `tmdb` — API key (not yet integrated)

### 5. Validation Layer (`validators.py`)
- Input validation functions for all user-facing fields
- Format checkers: dates (YYYY-MM-DD), ratings (0-10), IMDb IDs (tt + 7 digits)
- ISO validators: language codes (2 lowercase), country codes (2 uppercase)
- Enum validators: watch_status (unwatched|watching|watched)

### 6. Import Layer (`importer.py`, `snapshot_importer.py`)
- **Direct Import** (`importer.py`): Scan local directory, move files, organize into folders
- **Snapshot Import** (`snapshot_importer.py`): Import from JSON snapshots without file access
  - NEW: Metadata-only import (records film info without moving files) — essential for WSL
  - Analyzes snapshots, generates import plans, executes imports
- **Associated Files**: Collects subtitles and posters, associates with films

### 7. Formatting Layer (`formatters.py`)
- Terminal output using Rich library
- `create_films_table()` — Display films in table format
- `display_film_detail()` — Panel-based detail view
- Rating-aware styling (green ≥8, yellow ≥6, red <6)

## Database Schema

### Table Definitions

| Table | Columns | Purpose |
|-------|---------|---------|
| `films` | id, title, imdb_id, tmdb_id, original_language_id, release_date, rating, plot_summary, poster_path, file_path, added_date | Core film metadata |
| `languages` | id, code, name | ISO 639-1 language reference |
| `countries` | id, code, name | ISO 3166-1 country reference |
| `keywords` | id, tag, category | Genre/theme/mood/topic tags |
| `subtitles` | id, film_id, language_id, file_path, source, opensubtitles_id, opensubtitles_hash, added_date | Multi-language subtitles per film |
| `user_data` | id, film_id, user_rating, watch_status, watch_date, personal_notes, added_date, last_updated | Personal watch history & ratings |
| `film_languages` | film_id, language_id | M:M junction for languages |
| `film_countries` | film_id, country_id | M:M junction for countries |
| `film_keywords` | film_id, keyword_id | M:M junction for keywords |

### Indexes
- `idx_films_imdb_id`, `idx_films_tmdb_id` — Fast ID lookups
- `idx_films_title`, `idx_films_release_date` — Search/filter optimization
- `idx_user_data_watch_status` — Filter by watched status
- Foreign key constraints with CASCADE DELETE for data integrity

## Data Flow

### Adding a Film (Example)
```
User → CLI.add() → Validators (check IMDb ID format)
  → Database.add_film() → Create Film + UserData + Language/Country/Keyword relations
  → SQLite (transactional insert across 5 tables)
  → User confirmation
```

### Querying Films (Example)
```
User → CLI.list() with filters (language=en, min_rating=7, keywords=["Sci-Fi"])
  → Database.get_all_films(filters={...})
  → SQL: SELECT films.* FROM films
         JOIN film_languages ON films.id = film_languages.film_id
         JOIN languages ON film_languages.language_id = languages.id
         JOIN film_keywords ON films.id = film_keywords.film_id
         WHERE languages.code = 'en' AND films.rating >= 7 ...
  → Formatters.create_films_table()
  → Rich table → Terminal
```

### Importing from Snapshot (NEW)
```
External Drive (E:\Videos\MovieLibrary)
  ↓ (snapshot created from Windows)
Snapshot JSON (drive_snapshot_cleaned.json)
  ↓ (read from WSL)
SnapshotImporter.analyze() → Identify 371 films
  ↓
SnapshotImporter.get_import_plan() → Create import actions
  ↓
SnapshotImporter.import_from_plan(metadata_only=True)
  → For each film: Database.add_film(title, year, file_path)
  ↓ (no file movement, just metadata)
SQLite database populated with 378 films
```

## Key Algorithms

### Filename Parsing (`importer.py`)
Extracts title and year from filenames with regex patterns:
- Pattern 1: `"Title (Year).mkv"` → Extract (title, year)
- Pattern 2: `"Title_Year.mkv"` → Extract (title, year)
- Fallback: Return title only (no year)

### Snapshot Analysis (`snapshot_importer.py`)
Categorizes files by extension:
- Movie files: `.mkv`, `.mp4`, `.avi`, `.mov`, `.flv`, `.wmv`, `.webm`
- Subtitles: `.srt`, `.ass`, `.ssa`, `.sub`, `.vtt`
- Posters: `.jpg`, `.png`, `.bmp`, `.gif`
- Correlates associated files (subtitles/posters matching movie stem)

### Cleanup Detection (`cleanup.py`)
Identifies non-film files using pattern matching:
- Trailers, YouTube downloads, tech-spec files
- Patterns: "trailer", "1080p", "BluRay", "YTS.AM", "RARBG", etc.

## File Organization

**WSL Layout** (`/home/sdevrajk/projects/movie-club/`):
```
src/movie_club/          ← Production code (2000+ lines)
  ├── cli.py             ← CLI entry point
  ├── database.py        ← Core database operations
  ├── models.py          ← Pydantic data models
  ├── config.py          ← Configuration management
  ├── importer.py        ← Direct import logic
  ├── snapshot.py        ← Directory snapshots
  ├── snapshot_importer.py ← Snapshot-based import (ENHANCED: metadata-only)
  ├── cleanup.py         ← Cleanup utilities
  ├── validators.py      ← Input validation
  └── formatters.py      ← Terminal output
tests/                   ← Test suite (6 modules)
configs/config.yaml      ← Default configuration
data/films.db           ← SQLite database (378 films)
docs/                   ← Documentation
```

**External Drive Layout** (`E:\Videos\MovieLibrary\`):
```
MovieLibrary/
  ├── Film Group/
  ├── Japanese film/
  ├── European film/
  └── ... (organized by region/director)
```

## Configuration

**Config File**: `configs/config.yaml`

```yaml
database:
  path: /home/sdevrajk/projects/movie-club/data/films.db
  auto_init: true

storage:
  external_drive_path: /mnt/e/Videos/MovieLibrary
  posters_subdir: posters
  films_subdir: films
  new_movies_subdir: new_movies

display:
  color_enabled: true
  table_max_width: 140
  poster_thumbnail_width: 50

tmdb:
  api_key: null  # Not yet integrated
  language: en-US

default_language: en
default_country: US
```

**Configuration Modification**:
```bash
movie config set storage.external_drive_path /path/to/drive
movie config get database.path
movie config show  # Display all settings
```

## Error Handling

- **Validation Layer**: Pydantic validators reject invalid input (e.g., bad IMDb ID format)
- **Database Layer**: SQLite constraints prevent corrupt data (foreign keys, unique constraints)
- **CLI Layer**: Typer provides helpful error messages for command syntax errors
- **Transaction Management**: Database operations wrap in try/except with rollback on failure
- **File Operations**: Check existence before operations, provide clear error messages

## Performance Considerations

### Current State (378 films)
- **Query Performance**: Indexed queries execute in <100ms
- **Memory Usage**: Minimal (full database loads in memory easily)
- **Startup Time**: <500ms (config + database connection)

### Scaling to 1000+ films
- **Index Strategy**: Current indexes on (imdb_id, title, release_date, watch_status) sufficient
- **Query Optimization**: Use cursor efficiently, avoid N+1 queries
- **SQLite Limits**: Designed for ~10K tables/columns; 1000 films well within limits
- **No Concurrent Writes**: Solo user, no locking concerns

### Intermittent Access Pattern
- SQLite ideal for occasional access (no server required)
- Database persists on disk, survives disconnections
- Snapshot-based import allows working offline

## Planned Integrations (Not Yet Implemented)

### Claude LLM API
- Natural language query parser: `"find films about climate change, rated >7, non-English"`
- Parse query → extract filters (keywords, rating, language)
- Translate to `Database.get_all_films(filters)` call
- Return recommendations

### TMDb API
- Enrich metadata (actors, detailed genre, budget, revenue)
- Fetch posters automatically
- Add `get_tmdb_data()` method to database layer

### IMDb API / OpenSubtitles API
- Similar enrichment pattern
- Subtitle sync (currently manual)

## Testing

**Test Coverage**:
- `test_database.py` — CRUD, schema, transactions
- `test_models.py` — Pydantic validation
- `test_config.py` — Configuration loading
- `test_validators.py` — Input validators
- `test_importer.py` — Filename parsing, import logic
- `test_cli.py` — Command execution (partial)

**Run Tests**:
```bash
cd /home/sdevrajk/projects/movie-club
pytest tests/ -v --cov=src/movie_club --cov-report=html
```

## Future Architecture Improvements

1. **Async Database Operations** — For large imports, consider async SQLite wrapper
2. **Caching Layer** — Cache frequently accessed films (LRU cache)
3. **Full-Text Search** — Enable FTS5 for powerful text search
4. **Poster Management** — Store posters in external drive folder, manage references
5. **Backup/Sync** — Export/import via JSON, cloud sync
