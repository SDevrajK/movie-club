"""Tests for configuration management."""

import pytest
import tempfile
from pathlib import Path
import yaml
from movie_club.config import ConfigManager, AppConfig, find_project_root


def test_find_project_root(tmp_path, monkeypatch):
    """Test finding project root by looking for pyproject.toml."""
    # Create a pyproject.toml file
    pyproject_file = tmp_path / "pyproject.toml"
    pyproject_file.write_text("[build-system]\n")

    # Change to tmp directory
    monkeypatch.chdir(tmp_path)

    root = find_project_root()
    assert root == tmp_path


def test_find_project_root_from_subdirectory(tmp_path, monkeypatch):
    """Test finding project root from subdirectory."""
    # Create pyproject.toml at root
    pyproject_file = tmp_path / "pyproject.toml"
    pyproject_file.write_text("[build-system]\n")

    # Create subdirectory
    subdir = tmp_path / "src" / "movie_club"
    subdir.mkdir(parents=True)

    monkeypatch.chdir(subdir)

    root = find_project_root()
    assert root == tmp_path


def test_config_manager_loads_default_config(tmp_path):
    """Test that ConfigManager loads default config when file doesn't exist."""
    config_path = tmp_path / "config.yaml"
    config_mgr = ConfigManager(str(config_path))

    assert config_mgr.config is not None
    assert config_mgr.config.database.auto_init is True
    assert config_mgr.config.display.color_enabled is True
    # Path is resolved to absolute, so just check it ends with the default
    assert config_mgr.config.database.path.endswith("data/films.db")


def test_config_manager_loads_yaml_config(tmp_path):
    """Test that ConfigManager loads configuration from YAML file."""
    config_path = tmp_path / "config.yaml"
    config_data = {
        "database": {"path": "custom.db", "auto_init": False},
        "display": {"color_enabled": False, "table_max_width": 100},
    }

    with open(config_path, "w") as f:
        yaml.dump(config_data, f)

    config_mgr = ConfigManager(str(config_path))

    assert config_mgr.config.database.path != "custom.db"  # Path is resolved
    assert config_mgr.config.database.auto_init is False
    assert config_mgr.config.display.color_enabled is False
    assert config_mgr.config.display.table_max_width == 100


def test_config_manager_update_config(tmp_path):
    """Test updating configuration."""
    config_path = tmp_path / "config.yaml"
    config_mgr = ConfigManager(str(config_path))

    config_mgr.update_config("display.color_enabled", False)

    assert config_mgr.config.display.color_enabled is False

    # Verify file was saved
    with open(config_path, "r") as f:
        saved_data = yaml.safe_load(f)
    assert saved_data["display"]["color_enabled"] is False


def test_config_manager_get_config(tmp_path):
    """Test getting configuration values."""
    config_path = tmp_path / "config.yaml"
    config_mgr = ConfigManager(str(config_path))

    # Get entire config
    config = config_mgr.get_config()
    assert isinstance(config, AppConfig)

    # Get nested value
    color_enabled = config_mgr.get_config("display.color_enabled")
    assert color_enabled is True

    # Get database path
    db_path = config_mgr.get_config("database.path")
    assert db_path is not None


def test_config_manager_get_config_dict(tmp_path):
    """Test getting configuration as dictionary."""
    config_path = tmp_path / "config.yaml"
    config_mgr = ConfigManager(str(config_path))

    config_dict = config_mgr.get_config_dict()

    assert isinstance(config_dict, dict)
    assert "database" in config_dict
    assert "display" in config_dict
    assert "storage" in config_dict
    assert "tmdb" in config_dict


def test_config_manager_invalid_yaml(tmp_path):
    """Test that invalid YAML raises error."""
    config_path = tmp_path / "config.yaml"
    config_path.write_text("{ invalid yaml: [")

    with pytest.raises(ValueError, match="Invalid YAML"):
        ConfigManager(str(config_path))


def test_config_manager_invalid_config_data(tmp_path):
    """Test that invalid config data raises error."""
    config_path = tmp_path / "config.yaml"
    config_data = {
        "database": {"path": "test.db"},
        "display": {"table_max_width": -1},  # Invalid: must be >= 80
    }

    with open(config_path, "w") as f:
        yaml.dump(config_data, f)

    with pytest.raises(ValueError, match="Invalid configuration"):
        ConfigManager(str(config_path))


def test_app_config_validation():
    """Test AppConfig validation."""
    # Valid config
    config = AppConfig(
        default_language="en",
        default_country="US"
    )
    assert config.default_language == "en"

    # Invalid table_max_width
    with pytest.raises(ValueError):
        AppConfig(
            display={"table_max_width": 50}  # Too small
        )
