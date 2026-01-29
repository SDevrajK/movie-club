"""Configuration management for Movie Club."""

from pathlib import Path
from typing import Optional, Dict, Any
import os
import yaml
from pydantic import BaseModel, Field


def find_project_root() -> Path:
    """Find project root by looking for pyproject.toml.

    Search strategy:
    1. Check MOVIECLUB_HOME environment variable
    2. Search from current directory upwards for pyproject.toml
    3. Use package installation location to find project root
    4. Fall back to current directory

    Returns:
        Path to project root directory
    """
    # Check environment variable first
    if "MOVIECLUB_HOME" in os.environ:
        env_path = Path(os.environ["MOVIECLUB_HOME"])
        if env_path.exists():
            return env_path

    # Search current directory and parents for pyproject.toml
    current = Path.cwd()
    for parent in [current] + list(current.parents):
        if (parent / "pyproject.toml").exists():
            return parent

    # Try to find project root using package location
    try:
        import movie_club
        package_path = Path(movie_club.__file__).parent
        # Go up from src/movie_club/ to project root
        if package_path.parent.name == "src":
            potential_root = package_path.parent.parent
            if (potential_root / "pyproject.toml").exists():
                return potential_root
    except (ImportError, AttributeError):
        pass

    # Fall back to current directory
    return current


class DatabaseConfig(BaseModel):
    """Database configuration."""

    path: str = Field(default="data/films.db")
    auto_init: bool = Field(default=True)

    class Config:
        """Pydantic config."""

        json_schema_extra = {"description": "SQLite database settings"}


class DisplayConfig(BaseModel):
    """Display/formatting configuration."""

    color_enabled: bool = Field(default=True)
    table_max_width: int = Field(default=140, ge=80)
    poster_thumbnail_width: int = Field(default=50, ge=20)

    class Config:
        """Pydantic config."""

        json_schema_extra = {"description": "CLI display and formatting options"}


class StorageConfig(BaseModel):
    """External storage configuration for films and posters."""

    external_drive_path: Optional[str] = None
    posters_subdir: str = Field(default="posters")
    films_subdir: str = Field(default="films")
    new_movies_subdir: str = Field(default="new_movies")

    class Config:
        """Pydantic config."""

        json_schema_extra = {"description": "External drive storage paths (all relative to external_drive_path)"}


class TMDbConfig(BaseModel):
    """TMDb API configuration."""

    api_key: Optional[str] = None
    language: str = Field(default="en-US")

    class Config:
        """Pydantic config."""

        json_schema_extra = {"description": "The Movie Database (TMDb) API settings"}


class AppConfig(BaseModel):
    """Main application configuration."""

    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    display: DisplayConfig = Field(default_factory=DisplayConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    tmdb: TMDbConfig = Field(default_factory=TMDbConfig)
    default_language: str = Field(default="en")
    default_country: str = Field(default="US")

    class Config:
        """Pydantic config."""

        json_schema_extra = {"description": "Complete application configuration"}


class ConfigManager:
    """Load and manage application configuration."""

    def __init__(self, config_path: str = "configs/config.yaml"):
        """Initialize configuration manager.

        Args:
            config_path: Path to YAML configuration file
        """
        # Find project root and resolve all paths relative to it
        self.project_root = find_project_root()

        # Resolve config path relative to project root if it's relative
        config_path_obj = Path(config_path)
        if not config_path_obj.is_absolute():
            self.config_path = self.project_root / config_path_obj
        else:
            self.config_path = config_path_obj

        self.config: AppConfig = self._load_config()
        self._resolve_paths()

    def _load_config(self) -> AppConfig:
        """Load configuration from YAML file or use defaults.

        Returns:
            AppConfig object with loaded or default values

        Raises:
            ValueError: If configuration file exists but is invalid
        """
        if self.config_path.exists():
            try:
                with open(self.config_path, "r") as f:
                    config_data = yaml.safe_load(f) or {}
            except yaml.YAMLError as e:
                raise ValueError(f"Invalid YAML in config file: {e}")

            try:
                return AppConfig(**config_data)
            except Exception as e:
                raise ValueError(f"Invalid configuration: {e}")
        else:
            # Return default configuration
            return AppConfig()

    def _resolve_paths(self) -> None:
        """Resolve relative paths in config to absolute paths based on project root."""
        # Resolve database path
        db_path = Path(self.config.database.path)
        if not db_path.is_absolute():
            self.config.database.path = str(self.project_root / db_path)

    def save_config(self) -> None:
        """Save current configuration to YAML file.

        Creates parent directories if needed.
        """
        self.config_path.parent.mkdir(parents=True, exist_ok=True)

        config_dict = self.config.model_dump()
        with open(self.config_path, "w") as f:
            yaml.dump(config_dict, f, default_flow_style=False, sort_keys=False)

    def update_config(self, key: str, value: Any) -> None:
        """Update a configuration value using dot notation.

        Args:
            key: Configuration key (e.g., 'storage.external_drive_path', 'database.path')
            value: New value for the key

        Raises:
            KeyError: If key path doesn't exist
            ValueError: If value is invalid for that key
        """
        keys = key.split(".")
        obj = self.config

        # Navigate to parent object
        for k in keys[:-1]:
            obj = getattr(obj, k)

        # Set the value
        field_name = keys[-1]
        setattr(obj, field_name, value)

        # Save to file
        self.save_config()

    def get_config(self, key: Optional[str] = None) -> Any:
        """Get configuration value using dot notation.

        Args:
            key: Configuration key (e.g., 'storage.external_drive_path', 'database.path')
                 If None, returns entire config

        Returns:
            Configuration value
        """
        if key is None:
            return self.config

        keys = key.split(".")
        obj = self.config

        for k in keys:
            obj = getattr(obj, k)

        return obj

    def get_config_dict(self) -> Dict[str, Any]:
        """Get configuration as a nested dictionary.

        Returns:
            Dictionary representation of config
        """
        return self.config.model_dump()

    @staticmethod
    def create_default_config(config_path: str = "configs/config.yaml") -> None:
        """Create a default configuration file.

        Args:
            config_path: Path where to save the default config
        """
        config_path_obj = Path(config_path)
        config_path_obj.parent.mkdir(parents=True, exist_ok=True)

        default_config = AppConfig()
        with open(config_path_obj, "w") as f:
            yaml.dump(default_config.model_dump(), f, default_flow_style=False, sort_keys=False)
