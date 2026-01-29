# Movie Club

A command-line film library management system with intelligent recommendations powered by Claude LLM.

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
**Interface**: Command-line + Claude LLM suggestions skill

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
├── CLAUDE.md           # Technical guidance and session context
├── README.md           # This file
├── docs/
│   ├── prd/           # Product Requirement Documents
│   ├── tasks/         # Task lists
│   └── research/      # Research and design notes
├── scripts/           # Main application scripts
├── configs/           # Configuration files
├── data/              # Local data (database schemas, samples)
└── results/           # Output and logs
```

## Installation

*(To be added)*

## Contact

Sayeed Devraj-Kizuk
