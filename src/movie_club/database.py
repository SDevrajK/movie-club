"""Database operations for Movie Club."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, date
from pathlib import Path
from typing import Optional, List, Dict, Any
from .models import Film, FilmCreate, UserData, WatchStatus


class FilmDatabase:
    """SQLite database manager for films."""

    def __init__(self, db_path: str = "data/films.db"):
        """Initialize database connection.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def get_connection(self):
        """Get database connection with context manager."""
        conn = sqlite3.connect(str(self.db_path))
        # Enable foreign keys and return rows as dicts
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self) -> bool:
        """Initialize database schema with all tables.

        Returns:
            True if initialization successful
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Reference tables (no dependencies)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS languages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS countries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS keywords (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    type TEXT CHECK(type IN ('genre','theme','mood','topic')) DEFAULT 'topic'
                )
            """)

            # Films table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS films (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    imdb_id TEXT UNIQUE,
                    tmdb_id INTEGER UNIQUE,
                    original_language_id INTEGER REFERENCES languages(id),
                    release_date DATE,
                    rating REAL CHECK(rating >= 0 AND rating <= 10),
                    plot_summary TEXT,
                    poster_path TEXT,
                    file_path TEXT,
                    directory_path TEXT UNIQUE,
                    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Junction tables
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS film_countries (
                    film_id INTEGER REFERENCES films(id) ON DELETE CASCADE,
                    country_id INTEGER REFERENCES countries(id),
                    PRIMARY KEY (film_id, country_id)
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS film_keywords (
                    film_id INTEGER REFERENCES films(id) ON DELETE CASCADE,
                    keyword_id INTEGER REFERENCES keywords(id),
                    PRIMARY KEY (film_id, keyword_id)
                )
            """)

            # Subtitles table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS subtitles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    film_id INTEGER REFERENCES films(id) ON DELETE CASCADE,
                    language_id INTEGER REFERENCES languages(id),
                    file_path TEXT NOT NULL,
                    source TEXT CHECK(source IN ('manual','opensubtitles','subscene')) DEFAULT 'manual',
                    opensubtitles_id TEXT,
                    opensubtitles_hash TEXT,
                    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # User data table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    film_id INTEGER UNIQUE REFERENCES films(id) ON DELETE CASCADE,
                    user_rating REAL CHECK(user_rating >= 0 AND user_rating <= 10),
                    watch_status TEXT CHECK(watch_status IN ('not_watched','watched','in_progress','wishlist')) DEFAULT 'not_watched',
                    watch_date DATE,
                    personal_notes TEXT,
                    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Film files table (for multi-file support)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS film_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    film_id INTEGER NOT NULL REFERENCES films(id) ON DELETE CASCADE,
                    file_path TEXT NOT NULL,
                    file_type TEXT CHECK(file_type IN ('primary','multipart','resolution_variant')) DEFAULT 'primary',
                    resolution TEXT,
                    part_number INTEGER,
                    file_size_bytes INTEGER,
                    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(film_id, file_path)
                )
            """)

            # Create indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_films_imdb_id ON films(imdb_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_films_tmdb_id ON films(tmdb_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_films_title ON films(title)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_films_release_date ON films(release_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_films_directory_path ON films(directory_path)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_subtitles_film_id ON subtitles(film_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_keywords_name ON keywords(name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_data_film_id ON user_data(film_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_data_watch_status ON user_data(watch_status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_film_files_film_id ON film_files(film_id)")

            conn.commit()

        # Populate reference data on first init
        self._populate_reference_data()
        self.validate_schema()
        return True

    def _populate_reference_data(self) -> None:
        """Populate common languages and countries on first init."""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Check if already populated
            cursor.execute("SELECT COUNT(*) FROM languages")
            if cursor.fetchone()[0] == 0:
                # Add common languages
                languages = [
                    ("en", "English"),
                    ("fr", "French"),
                    ("es", "Spanish"),
                    ("de", "German"),
                    ("it", "Italian"),
                    ("ja", "Japanese"),
                    ("zh", "Chinese"),
                    ("ru", "Russian"),
                    ("pt", "Portuguese"),
                    ("ko", "Korean"),
                ]
                cursor.executemany(
                    "INSERT INTO languages (code, name) VALUES (?, ?)",
                    languages
                )

            # Check if countries already populated
            cursor.execute("SELECT COUNT(*) FROM countries")
            if cursor.fetchone()[0] == 0:
                # Add common countries
                countries = [
                    ("US", "United States"),
                    ("FR", "France"),
                    ("ES", "Spain"),
                    ("DE", "Germany"),
                    ("IT", "Italy"),
                    ("JP", "Japan"),
                    ("CN", "China"),
                    ("RU", "Russia"),
                    ("GB", "United Kingdom"),
                    ("CA", "Canada"),
                ]
                cursor.executemany(
                    "INSERT INTO countries (code, name) VALUES (?, ?)",
                    countries
                )

            conn.commit()

    def validate_schema(self) -> bool:
        """Validate that database schema matches expected structure.

        Returns:
            True if schema is valid

        Raises:
            RuntimeError: If schema validation fails
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Check films table exists and has required columns
            cursor.execute("PRAGMA table_info(films)")
            films_columns = {row[1] for row in cursor.fetchall()}

            required_films_columns = {
                "id", "title", "imdb_id", "tmdb_id", "original_language_id",
                "release_date", "rating", "plot_summary", "poster_path",
                "file_path", "directory_path", "added_date"
            }

            if not required_films_columns.issubset(films_columns):
                raise RuntimeError(
                    f"Films table missing columns: {required_films_columns - films_columns}"
                )

        return True

    def get_or_create_language(self, code: str, name: str) -> int:
        """Get or create language reference.

        Args:
            code: ISO 639-1 language code (e.g., 'en', 'fr')
            name: Language name

        Returns:
            Language ID
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT id FROM languages WHERE code = ?", (code,))
            result = cursor.fetchone()

            if result:
                return result[0]

            cursor.execute("INSERT INTO languages (code, name) VALUES (?, ?)", (code, name))
            conn.commit()
            return cursor.lastrowid

    def get_or_create_country(self, code: str, name: str) -> int:
        """Get or create country reference.

        Args:
            code: ISO 3166-1 country code (e.g., 'US', 'FR')
            name: Country name

        Returns:
            Country ID
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT id FROM countries WHERE code = ?", (code,))
            result = cursor.fetchone()

            if result:
                return result[0]

            cursor.execute("INSERT INTO countries (code, name) VALUES (?, ?)", (code, name))
            conn.commit()
            return cursor.lastrowid

    def get_or_create_keyword(self, name: str, keyword_type: str = "topic") -> int:
        """Get or create keyword.

        Args:
            name: Keyword name
            keyword_type: Keyword type (genre, theme, mood, topic)

        Returns:
            Keyword ID
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT id FROM keywords WHERE name = ?", (name,))
            result = cursor.fetchone()

            if result:
                return result[0]

            cursor.execute(
                "INSERT INTO keywords (name, type) VALUES (?, ?)",
                (name, keyword_type)
            )
            conn.commit()
            return cursor.lastrowid

    def add_film(
        self,
        film: FilmCreate,
        countries: Optional[List[Dict[str, str]]] = None,
        keywords: Optional[List[Dict[str, str]]] = None
    ) -> int:
        """Add film to database.

        Args:
            film: FilmCreate model with film data
            countries: List of dicts with 'code' and 'name' keys
            keywords: List of dicts with 'name' and 'type' keys

        Returns:
            Film ID
        """
        # Get or create reference data first
        country_ids = []
        if countries:
            for country in countries:
                cid = self.get_or_create_country(country["code"], country["name"])
                country_ids.append(cid)

        keyword_ids = []
        if keywords:
            for keyword in keywords:
                kid = self.get_or_create_keyword(
                    keyword["name"],
                    keyword.get("type", "topic")
                )
                keyword_ids.append(kid)

        # Now add film with all relations in single transaction
        with self.get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute(
                """INSERT INTO films
                   (title, imdb_id, tmdb_id, original_language_id, release_date,
                    rating, plot_summary, poster_path, file_path, directory_path)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    film.title,
                    film.imdb_id,
                    film.tmdb_id,
                    film.original_language_id,
                    film.release_date,
                    film.rating,
                    film.plot_summary,
                    film.poster_path,
                    film.file_path,
                    getattr(film, 'directory_path', None),
                )
            )
            film_id = cursor.lastrowid

            # Add countries
            for country_id in country_ids:
                cursor.execute(
                    "INSERT INTO film_countries (film_id, country_id) VALUES (?, ?)",
                    (film_id, country_id)
                )

            # Add keywords
            for keyword_id in keyword_ids:
                cursor.execute(
                    "INSERT INTO film_keywords (film_id, keyword_id) VALUES (?, ?)",
                    (film_id, keyword_id)
                )

            conn.commit()

        return film_id

    def get_film(self, film_id: int) -> Optional[Film]:
        """Get film by ID with all relations.

        Args:
            film_id: Film ID

        Returns:
            Film model with all relations, or None if not found
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Get film
            cursor.execute("SELECT * FROM films WHERE id = ?", (film_id,))
            film_row = cursor.fetchone()

            if not film_row:
                return None

            # Get countries
            cursor.execute(
                """SELECT c.id, c.code, c.name FROM countries c
                   JOIN film_countries fc ON c.id = fc.country_id
                   WHERE fc.film_id = ?""",
                (film_id,)
            )
            countries = [
                {"id": row[0], "code": row[1], "name": row[2]}
                for row in cursor.fetchall()
            ]

            # Get keywords
            cursor.execute(
                """SELECT k.id, k.name, k.type FROM keywords k
                   JOIN film_keywords fk ON k.id = fk.keyword_id
                   WHERE fk.film_id = ?""",
                (film_id,)
            )
            keywords = [
                {"id": row[0], "name": row[1], "type": row[2]}
                for row in cursor.fetchall()
            ]

            # Get subtitles
            cursor.execute(
                "SELECT id, film_id, language_id, file_path, source, opensubtitles_id, opensubtitles_hash, added_date FROM subtitles WHERE film_id = ?",
                (film_id,)
            )
            subtitles = [dict(row) for row in cursor.fetchall()]

            # Get user data
            cursor.execute(
                "SELECT id, film_id, user_rating, watch_status, watch_date, personal_notes, added_date, last_updated FROM user_data WHERE film_id = ?",
                (film_id,)
            )
            user_data_row = cursor.fetchone()
            user_data = dict(user_data_row) if user_data_row else None

            # Build Film model
            film_dict = dict(film_row)
            film_dict["countries"] = countries
            film_dict["keywords"] = keywords
            film_dict["subtitles"] = subtitles
            film_dict["user_data"] = user_data

            return Film(**film_dict)

    def get_all_films(self, filters: Optional[Dict[str, Any]] = None) -> List[Film]:
        """Get all films with optional filters.

        Args:
            filters: Dict with optional filter keys:
                - language_id: Filter by original language
                - country_id: Filter by country
                - min_rating: Filter by minimum rating
                - watch_status: Filter by watch status
                - keyword_id: Filter by keyword

        Returns:
            List of Film models
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            query = "SELECT DISTINCT f.id FROM films f"
            params = []

            if filters:
                if "language_id" in filters:
                    query += " WHERE f.original_language_id = ?"
                    params.append(filters["language_id"])

                if "country_id" in filters:
                    query += " JOIN film_countries fc ON f.id = fc.film_id"
                    if "WHERE" in query:
                        query += " AND fc.country_id = ?"
                    else:
                        query += " WHERE fc.country_id = ?"
                    params.append(filters["country_id"])

                if "min_rating" in filters:
                    if "WHERE" in query:
                        query += " AND f.rating >= ?"
                    else:
                        query += " WHERE f.rating >= ?"
                    params.append(filters["min_rating"])

                if "watch_status" in filters:
                    query += " JOIN user_data ud ON f.id = ud.film_id"
                    if "WHERE" in query:
                        query += " AND ud.watch_status = ?"
                    else:
                        query += " WHERE ud.watch_status = ?"
                    params.append(filters["watch_status"])

                if "keyword_id" in filters:
                    query += " JOIN film_keywords fk ON f.id = fk.film_id"
                    if "WHERE" in query:
                        query += " AND fk.keyword_id = ?"
                    else:
                        query += " WHERE fk.keyword_id = ?"
                    params.append(filters["keyword_id"])

            cursor.execute(query, params)
            film_ids = [row[0] for row in cursor.fetchall()]

        return [self.get_film(film_id) for film_id in film_ids if self.get_film(film_id)]

    def update_film(self, film_id: int, **kwargs) -> bool:
        """Update film fields.

        Args:
            film_id: Film ID
            **kwargs: Fields to update

        Returns:
            True if update successful
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Build update query
            valid_fields = {
                "title", "imdb_id", "tmdb_id", "original_language_id",
                "release_date", "rating", "plot_summary", "poster_path", "file_path"
            }
            fields_to_update = {k: v for k, v in kwargs.items() if k in valid_fields}

            if not fields_to_update:
                return False

            set_clause = ", ".join([f"{k} = ?" for k in fields_to_update.keys()])
            values = list(fields_to_update.values()) + [film_id]

            cursor.execute(
                f"UPDATE films SET {set_clause} WHERE id = ?",
                values
            )
            conn.commit()

        return cursor.rowcount > 0

    def delete_film(self, film_id: int) -> bool:
        """Delete film (cascades to all related data).

        Args:
            film_id: Film ID

        Returns:
            True if deletion successful
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM films WHERE id = ?", (film_id,))
            conn.commit()

        return cursor.rowcount > 0

    def add_subtitle(
        self,
        film_id: int,
        language_id: int,
        file_path: str,
        source: str = "manual"
    ) -> int:
        """Add subtitle track to film.

        Args:
            film_id: Film ID
            language_id: Language ID
            file_path: Subtitle file path
            source: Subtitle source (manual, opensubtitles, subscene)

        Returns:
            Subtitle ID
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO subtitles (film_id, language_id, file_path, source) VALUES (?, ?, ?, ?)",
                (film_id, language_id, file_path, source)
            )
            conn.commit()

        return cursor.lastrowid

    def get_or_create_user_data(self, film_id: int) -> UserData:
        """Get or create user data for film.

        Args:
            film_id: Film ID

        Returns:
            UserData model
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT * FROM user_data WHERE film_id = ?", (film_id,))
            result = cursor.fetchone()

            if result:
                return UserData(**dict(result))

            # Create new user data
            cursor.execute(
                """INSERT INTO user_data (film_id, watch_status)
                   VALUES (?, ?)""",
                (film_id, WatchStatus.NOT_WATCHED.value)
            )
            conn.commit()

            cursor.execute("SELECT * FROM user_data WHERE film_id = ?", (film_id,))
            result = cursor.fetchone()

        return UserData(**dict(result))

    def update_user_data(self, film_id: int, **kwargs) -> bool:
        """Update user data for film.

        Args:
            film_id: Film ID
            **kwargs: Fields to update (user_rating, watch_status, watch_date, personal_notes)

        Returns:
            True if update successful
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Ensure user_data exists
            self.get_or_create_user_data(film_id)

            # Build update query
            valid_fields = {"user_rating", "watch_status", "watch_date", "personal_notes"}
            fields_to_update = {k: v for k, v in kwargs.items() if k in valid_fields}

            if not fields_to_update:
                return False

            fields_to_update["last_updated"] = datetime.now()

            set_clause = ", ".join([f"{k} = ?" for k in fields_to_update.keys()])
            values = list(fields_to_update.values()) + [film_id]

            cursor.execute(
                f"UPDATE user_data SET {set_clause} WHERE film_id = ?",
                values
            )
            conn.commit()

        return cursor.rowcount > 0

    def add_film_file(
        self,
        film_id: int,
        file_path: str,
        file_type: str = "primary",
        resolution: Optional[str] = None,
        part_number: Optional[int] = None,
        file_size_bytes: Optional[int] = None
    ) -> int:
        """Add file associated with a film.

        Args:
            film_id: Film ID
            file_path: Path to file
            file_type: Type of file (primary, multipart, resolution_variant)
            resolution: Resolution if applicable (e.g., '1080p', '720p')
            part_number: Part number if multipart
            file_size_bytes: File size in bytes

        Returns:
            Film file ID
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO film_files
                   (film_id, file_path, file_type, resolution, part_number, file_size_bytes)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (film_id, file_path, file_type, resolution, part_number, file_size_bytes)
            )
            conn.commit()

        return cursor.lastrowid

    def get_film_files(self, film_id: int) -> List[Dict[str, Any]]:
        """Get all files for a film.

        Args:
            film_id: Film ID

        Returns:
            List of film files
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """SELECT id, film_id, file_path, file_type, resolution, part_number,
                   file_size_bytes, added_date FROM film_files WHERE film_id = ?
                   ORDER BY file_type, part_number, file_path""",
                (film_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
