# Movie Club - Development Setup

## Prerequisites

- Python 3.9+
- SQLite3
- Claude API key
- TMDb/IMDb API access (optional, for metadata fetching)

## Installation

*(To be populated)*

## Project Structure

```
movie-club/
├── scripts/           # Main application
├── configs/           # Configuration templates
├── data/              # Local database schemas
└── tests/             # Test suite (when created)
```

## Configuration

Create a `.env` file with:
```
CLAUDE_API_KEY=your_key_here
TMDB_API_KEY=optional
IMDB_API_KEY=optional
EXTERNAL_DRIVE_PATH=/path/to/external/drive
```

## Development Workflow

*(To be populated)*

## Common Development Commands

*(To be populated)*

## Debugging

Use Python debugger in VSCode:
```bash
python -m debugpy --listen 5678 --wait-for-client scripts/main.py
```

## Dependencies

*(To be populated)*

## Troubleshooting

*(To be populated)*

## Virtual Environment Setup

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Helpful Resources

- [SQLite Documentation](https://www.sqlite.org/docs.html)
- [Claude API Docs](https://claude.ai/api)
- [TMDb API](https://www.themoviedb.org/settings/api)
