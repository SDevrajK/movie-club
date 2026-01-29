# Movie Club - Session Context

## Quick Reference

**Project**: Movie Club
**Location**: `/home/sdevrajk/projects/movie-club/`
**Purpose**: CLI-based film library management system with intelligent film suggestions using LLM
**Tech Stack**: Python, SQLite, Claude API

## Codebase Map

**Core Modules** (`src/movie_club/`):
- `cli.py` — Typer CLI interface (13 commands: add, list, show, update, watch, stats, config, snapshot, import-snapshot, etc.)
- `database.py` — SQLite operations with 8 tables (films, languages, countries, keywords, subtitles, user_data, M:M junctions)
- `models.py` — Pydantic data models with validators (Film, FilmCreate, UserData, Keyword, Language, Country, Subtitle)
- `config.py` — YAML-based configuration management with Pydantic validation
- `importer.py` — Movie file import logic (filename parsing, file organization, associated files)
- `snapshot.py` — Directory snapshot creation/loading (JSON manifests without direct filesystem access)
- `snapshot_importer.py` — Import from snapshots; NEW: metadata-only import (files not moved)
- `cleanup.py` — Identify trailers and files to remove from snapshots
- `validators.py` — Input validation (dates, ratings, IMDb IDs, ISO language/country codes)
- `formatters.py` — Terminal output (Rich tables, detail panels, rating-aware styling)

**Data Files**:
- `data/films.db` — SQLite database with 378 imported films
- `data/drive_snapshot_cleaned.json` — Directory snapshot of external drive (371 films, 667 subtitles)
- `configs/config.yaml` — Configuration file (database path, external drive, TMDb API key, display settings)

**Tests** (`tests/`): 6 test modules covering database, models, config, validators, importer, CLI

## Key Concepts

- **Hybrid Storage**: Metadata lives in SQLite (WSL accessible), films live on external Windows drive (accessed via snapshot)
- **Pydantic Models**: Strict type validation with nested relations (Film has Languages, Countries, Keywords, Subtitles)
- **Typer CLI**: Sophisticated command routing with nested subcommands and rich option parsing
- **Directory Snapshots**: JSON manifests of directory structures (solves WSL ↔ Windows drive access problem)
- **Metadata-Only Import**: Can import film info from snapshot without requiring file access (NEW: session 2026-01-27)
- **Database Schema**: Films at core, reference tables (languages, countries, keywords), M:M junctions, user tracking via user_data table
- **Configuration**: YAML config with smart path resolution (env var → pyproject.toml search → package location)

## Architecture Decisions

- **Database**: SQLite (serverless, portable, lives on external drive)
- **Storage**: Hybrid - metadata in DB, movie files + posters on external hard drive
- **Interface**: Command-line tool
- **Suggestions**: Claude LLM parses natural language requests into structured queries
- **Scale**: 100-1000 films (solo user, intermittent access)

## Current Session Context
<!-- Auto-managed by /save-context -->

**Last Updated**: 2026-01-27 (Session 2)
**Session Focus**: System review, documentation update, and planning Claude LLM integration
**System Status**: ~70% complete (core features solid, LLM integration pending)
**Database**: 378 films imported from snapshot

### Completion Status
- **Core Infrastructure**: ✅ 100% (database, models, CLI, config)
- **Film Management**: ✅ 100% (CRUD operations, filtering, sorting, watch tracking)
- **Import System**: ✅ 100% (snapshot analysis, metadata-only import working)
- **LLM Integration**: ⏳ 0% (planned but not started)
- **API Integration**: ⏳ 0% (TMDb/IMDb APIs configured but unused)
- **Documentation**: ⏳ 30% (CLAUDE.md updated, ARCHITECTURE/PROJECT_STATUS need detail)

### Next Task
**Start Claude LLM Integration (Natural Language Query Parser)**
- Add `suggest` command to CLI
- Parse natural language query using Claude
- Translate parsed requirements to database filters
- Execute filtered search and return recommendations
- Example: `movie suggest --query "find 3 recent films about immigration, rated >6.5, non-English"`

### Recent Completions (This Session)
- [x] Reviewed entire codebase (2000+ lines production code, well-architected)
- [x] Identified system is 70% complete (core stable, advanced features pending)
- [x] Enhanced `SnapshotImporter` with metadata-only import (no file movement)
- [x] Successfully imported 378 films into database from snapshot
- [x] Updated CLAUDE.md with accurate codebase map and key concepts
- [x] Created comprehensive analysis of what's been built vs. what's pending

### Recent Completions (Previous Session)
- [x] Database schema designed and implemented (8 tables with proper relations)
- [x] Data models created with validators (Pydantic)
- [x] CLI fully implemented (13 commands)
- [x] Configuration system built (YAML-based)
- [x] Import infrastructure created
- [x] 378 films successfully imported from external drive snapshot

### Key Session Notes
- **Blocker Resolved**: WSL/Windows external drive access → Solved with snapshot-based import
- **Architecture**: Proven sound — database operations fast, CLI responsive, Pydantic validation strict
- **Quality**: Code is well-structured, tests exist, follows Python conventions
- **Missing Pieces**: Claude LLM integration is the next logical step (aligns with stated purpose)
- **Data Quality**: 371 unique films with titles/years parsed; ~7 are special cases (lessons, duplicates with different formats)

### Quick Reference
- Main source: `src/movie_club/`
- Database: `data/films.db` (378 films)
- Config: `configs/config.yaml`
- Tests: `tests/` (6 modules, good coverage)
- Entry point: `python -m movie_club.cli` or `movie` (if installed)
