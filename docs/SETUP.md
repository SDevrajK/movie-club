# Movie Club — Development Setup

## Prerequisites

- Python 3.9+
- SQLite3
- TMDb API key (optional, for metadata fetching)

## Installation

```bash
python -m venv venv
source venv/bin/activate          # On Windows: venv\Scripts\activate
pip install -e .
```

## Configuration

Copy the example config and fill in your values:

```bash
cp configs/config.example.yaml configs/config.yaml
```

Set your TMDb API key and external-drive path in `configs/config.yaml`.

## Project Structure

```
movie-club/
├── src/movie_club/    # Application package
├── scripts/           # Import pipeline scripts
├── configs/           # Configuration templates
├── data/              # Local database and snapshots
└── tests/             # Test suite
```

## Running Tests

```bash
pytest tests/ -v
```

## Helpful Resources

- [SQLite Documentation](https://www.sqlite.org/docs.html)
- [TMDb API](https://www.themoviedb.org/settings/api)
