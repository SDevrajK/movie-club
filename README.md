# Movie Club

A command-line film library management system with natural-language film recommendations.

**Status**: In Development

## Overview

Movie Club is a personal film library management tool that:
1. **Organizes** your film collection with IMDb/TMDb metadata and poster artwork
2. **Suggests** films based on complex natural language criteria (e.g., "find 3 recent films about immigration, rated >6.5, in non-English languages")

## Architecture

**Database**: SQLite (serverless, portable)
**Storage**: Hybrid model
- Metadata (IMDb/TMDb info, ratings, keywords) → SQLite database
- Movie files & posters → External hard drive
**Interface**: Command-line + natural-language suggestions

## Quick Start

```bash
# Install dependencies
pip install -e .

# Configure TMDb API key
cp configs/config.example.yaml configs/config.yaml
# Edit configs/config.yaml and add your TMDb API key

# Import films
python scripts/01_parse_snapshot.py
python scripts/02_tmdb_lookup.py
python scripts/03_batch_import.py

# Use the CLI
movie list
movie stats
movie search "tokyo"
```

## Project Structure

```
movie-club/
├── README.md           # This file
├── docs/
│   ├── ARCHITECTURE.md # System design
│   └── research/      # Research and design notes
├── scripts/           # Import pipeline scripts
├── configs/           # Configuration templates
├── data/              # Local data (database, snapshots)
└── results/           # Output and logs
```

## Installation

```bash
pip install -e .
```

## Contact

Sayeed Devraj-Kizuk
