import pytest
import sqlite3
import os
import tempfile
from unittest.mock import patch
from database import DatabaseManager

@pytest.fixture
def mock_env_vars():
    """Mock environment variables for testing."""
    with patch.dict(os.environ, {
        "STRAVA_CLIENT_ID": "12345",
        "STRAVA_CLIENT_SECRET": "test_secret",
        "STRAVA_REFRESH_TOKEN": "test_refresh_token",
        "OPENWEATHER_API_KEY": "test_weather_key"
    }):
        yield

@pytest.fixture
def db_conn():
    """Provides a database connection with initialized tables using a temp file."""
    # Use a temporary file for the database to ensure persistence across connections
    fd, path = tempfile.mkstemp()
    try:
        os.close(fd)
        db_manager = DatabaseManager(db_path=path)
        conn = db_manager.get_connection()
        yield conn
        conn.close()
    finally:
        if os.path.exists(path):
            os.remove(path)

@pytest.fixture
def db_manager():
    """Provides a DatabaseManager instance with a temporary database."""
    fd, path = tempfile.mkstemp()
    os.close(fd)
    manager = DatabaseManager(db_path=path)
    yield manager
    if os.path.exists(path):
        os.remove(path)
