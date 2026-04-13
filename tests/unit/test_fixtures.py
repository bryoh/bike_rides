import sqlite3
import os

def test_mock_env_vars(mock_env_vars):
    """Verify mock_env_vars fixture works."""
    assert os.environ.get("STRAVA_CLIENT_ID") == "12345"
    assert os.environ.get("STRAVA_CLIENT_SECRET") == "test_secret"

def test_db_conn(db_conn):
    """Verify db_conn fixture works and tables are initialized."""
    cursor = db_conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = {row[0] for row in cursor.fetchall()}
    assert "activities" in tables
    assert "segments" in tables
    assert "segment_efforts" in tables
    assert "weather_cache" in tables

def test_db_manager(db_manager):
    """Verify db_manager fixture provides initialized database."""
    conn = db_manager.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = {row[0] for row in cursor.fetchall()}
    assert "activities" in tables
    conn.close()
