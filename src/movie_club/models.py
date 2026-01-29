"""Data models for Movie Club film library."""

from datetime import datetime, date
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class WatchStatus(str, Enum):
    """Film watch status options."""

    NOT_WATCHED = "not_watched"
    WATCHED = "watched"
    IN_PROGRESS = "in_progress"
    WISHLIST = "wishlist"


class KeywordType(str, Enum):
    """Type of keyword/tag."""

    GENRE = "genre"
    THEME = "theme"
    MOOD = "mood"
    TOPIC = "topic"


class Language(BaseModel):
    """Language reference."""

    id: int
    code: str = Field(min_length=2, max_length=2)
    name: str

    @field_validator("code")
    @classmethod
    def validate_code(cls, v):
        """Validate ISO 639-1 language code."""
        if not (len(v) == 2 and v.isalpha() and v.islower()):
            raise ValueError("Language code must be 2 lowercase letters (ISO 639-1)")
        return v


class Country(BaseModel):
    """Country reference."""

    id: int
    code: str = Field(min_length=2, max_length=2)
    name: str

    @field_validator("code")
    @classmethod
    def validate_code(cls, v):
        """Validate ISO 3166-1 country code."""
        if not (len(v) == 2 and v.isalpha() and v.isupper()):
            raise ValueError("Country code must be 2 uppercase letters (ISO 3166-1)")
        return v


class Keyword(BaseModel):
    """Keyword/tag for films."""

    id: int
    name: str
    type: KeywordType = KeywordType.TOPIC


class Subtitle(BaseModel):
    """Subtitle track for a film."""

    id: int
    film_id: int
    language_id: int
    file_path: str
    source: str = Field(default="manual")
    opensubtitles_id: Optional[str] = None
    opensubtitles_hash: Optional[str] = None
    added_date: datetime

    @field_validator("source")
    @classmethod
    def validate_source(cls, v):
        """Validate subtitle source."""
        valid = {"manual", "opensubtitles", "subscene"}
        if v not in valid:
            raise ValueError(f"Source must be one of {valid}")
        return v


class FilmFile(BaseModel):
    """File associated with a film (for multi-file support)."""

    id: int
    film_id: int
    file_path: str
    file_type: str = Field(default="primary")
    resolution: Optional[str] = None
    part_number: Optional[int] = None
    file_size_bytes: Optional[int] = None
    added_date: datetime

    @field_validator("file_type")
    @classmethod
    def validate_file_type(cls, v):
        """Validate file type."""
        valid = {"primary", "multipart", "resolution_variant"}
        if v not in valid:
            raise ValueError(f"File type must be one of {valid}")
        return v


class UserData(BaseModel):
    """User-specific data for a film."""

    id: int
    film_id: int
    user_rating: Optional[float] = None
    watch_status: WatchStatus = WatchStatus.NOT_WATCHED
    watch_date: Optional[date] = None
    personal_notes: Optional[str] = None
    added_date: datetime
    last_updated: datetime

    @field_validator("user_rating")
    @classmethod
    def validate_rating(cls, v):
        """Validate user rating is 0-10."""
        if v is not None and not (0 <= v <= 10):
            raise ValueError("User rating must be between 0 and 10")
        return v


class Film(BaseModel):
    """Film with all metadata."""

    id: int
    title: str
    imdb_id: Optional[str] = None
    tmdb_id: Optional[int] = None
    original_language_id: Optional[int] = None
    release_date: Optional[date] = None
    rating: Optional[float] = None
    plot_summary: Optional[str] = None
    poster_path: Optional[str] = None
    file_path: Optional[str] = None
    directory_path: Optional[str] = None
    added_date: datetime
    countries: List[Country] = Field(default_factory=list)
    keywords: List[Keyword] = Field(default_factory=list)
    subtitles: List[Subtitle] = Field(default_factory=list)
    film_files: List[FilmFile] = Field(default_factory=list)
    user_data: Optional[UserData] = None

    @field_validator("imdb_id")
    @classmethod
    def validate_imdb_id(cls, v):
        """Validate IMDb ID format."""
        if v is not None and not (v.startswith("tt") and len(v) >= 9 and v[2:].isdigit()):
            raise ValueError("IMDb ID must start with 'tt' followed by 7+ digits")
        return v

    @field_validator("rating")
    @classmethod
    def validate_rating(cls, v):
        """Validate rating is 0-10."""
        if v is not None and not (0 <= v <= 10):
            raise ValueError("Rating must be between 0 and 10")
        return v


class FilmCreate(BaseModel):
    """Film creation model (without ID and timestamps)."""

    title: str
    imdb_id: Optional[str] = None
    tmdb_id: Optional[int] = None
    original_language_id: Optional[int] = None
    release_date: Optional[date] = None
    rating: Optional[float] = None
    plot_summary: Optional[str] = None
    poster_path: Optional[str] = None
    file_path: Optional[str] = None
    directory_path: Optional[str] = None

    @field_validator("imdb_id")
    @classmethod
    def validate_imdb_id(cls, v):
        """Validate IMDb ID format."""
        if v is not None and not (v.startswith("tt") and len(v) >= 9 and v[2:].isdigit()):
            raise ValueError("IMDb ID must start with 'tt' followed by 7+ digits")
        return v

    @field_validator("rating")
    @classmethod
    def validate_rating(cls, v):
        """Validate rating is 0-10."""
        if v is not None and not (0 <= v <= 10):
            raise ValueError("Rating must be between 0 and 10")
        return v
