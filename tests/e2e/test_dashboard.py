import pytest
from playwright.sync_api import Page, expect
import subprocess
import time
import os
import sqlite3
from database import DatabaseManager

@pytest.fixture(scope="module", autouse=True)
def streamlit_server():
    """Starts the Streamlit server in a background process."""
    test_db = "test_cycling_data.db"
    os.environ["CYCLING_DB_PATH"] = test_db
    
    # Initialize and populate test DB
    db = DatabaseManager(db_path=test_db)
    with db.get_connection() as conn:
        cursor = conn.cursor()
        # Insert a mock activity
        cursor.execute("""
            INSERT INTO activities (activity_id, name, start_date, distance, moving_time, type)
            VALUES (1, 'Test Ride', '2024-01-01T10:00:00Z', 10000.0, 1800, 'Ride')
        """)
        # Insert a mock segment
        cursor.execute("""
            INSERT INTO segments (segment_id, name, distance, average_grade, elevation_high, elevation_low)
            VALUES (101, 'Test Hill', 1000.0, 5.0, 100.0, 50.0)
        """)
        # Insert a mock segment effort
        cursor.execute("""
            INSERT INTO segment_efforts (effort_id, segment_id, activity_id, start_date, elapsed_time, moving_time, average_heartrate)
            VALUES (1001, 101, 1, '2024-01-01T10:05:00Z', 300, 300, 150.0)
        """)
        conn.commit()

    # Start Streamlit
    # Use the python from the venv to run streamlit
    venv_python = "/home/bryo/zzz/bike_rides/.venv/bin/python"
    proc = subprocess.Popen([venv_python, "-m", "streamlit", "run", "app.py", 
                             "--server.port", "8501", 
                             "--server.headless", "true"])
    
    # Wait for server to be ready
    max_retries = 30
    import socket
    for _ in range(max_retries):
        try:
            with socket.create_connection(("localhost", 8501), timeout=1):
                break
        except (socket.timeout, ConnectionRefusedError):
            time.sleep(1)
    else:
        proc.terminate()
        pytest.fail("Streamlit server failed to start within 30 seconds")

    yield
    
    proc.terminate()
    proc.wait()
    if os.path.exists(test_db):
        os.remove(test_db)

def test_dashboard_title(page: Page):
    """Verifies that the dashboard title and main heading are visible."""
    page.goto("http://localhost:8501")
    # Wait for Streamlit to load
    page.wait_for_selector("h1", timeout=20000)
    
    # Check page title (browser tab)
    expect(page).to_have_title("Cycling Performance Dashboard")
    
    # Check main heading
    expect(page.get_by_text("Cycling Performance & Wind-Impact Dashboard")).to_be_visible()

def test_dashboard_tabs_visible(page: Page):
    """Verifies that the dashboard tabs are visible and clickable."""
    page.goto("http://localhost:8501")
    page.wait_for_selector("[data-baseweb='tab-list']", timeout=20000)
    
    expect(page.get_by_text("Training Load")).to_be_visible()
    expect(page.get_by_text("Climb Analysis")).to_be_visible()
    expect(page.get_by_text("Activity Log")).to_be_visible()
    expect(page.get_by_text("Matched Rides")).to_be_visible()
