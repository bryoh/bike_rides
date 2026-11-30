# Testing Suite & CI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement a comprehensive testing suite (Unit, Integration, E2E) and a GitHub Actions CI pipeline to ensure the stability and accuracy of the Bike Rides Dashboard.

**Architecture:** Layered testing strategy with Pytest, Responses for API mocking, and Playwright for UI automation.

**Tech Stack:** Pytest, pytest-playwright, responses, pytest-cov, GitHub Actions.

---

### Task 1: Setup Testing Environment

**Files:**
- Create: `tests/conftest.py`
- Modify: `requirements.txt`
- Modify: `.gitignore`

- [ ] **Step 1: Update `requirements.txt` with testing dependencies**

```text
pytest==8.1.1
pytest-playwright==0.4.4
pytest-cov==4.1.0
responses==0.25.0
httpx==0.27.0
```

- [ ] **Step 2: Install dependencies**

Run: `pip install -r requirements.txt`

- [ ] **Step 3: Create `tests/` directory structure**

Run: `mkdir -p tests/unit tests/integration tests/e2e`

- [ ] **Step 4: Create global `conftest.py` with in-memory DB fixture**

```python
import pytest
import sqlite3
import os
from database import init_db

@pytest.fixture
def db_conn():
    """Provides an in-memory SQLite connection with initialized schema."""
    conn = sqlite3.connect(":memory:")
    # We need to mock the path or pass the connection to init_db
    init_db(conn) # Assuming init_db can take a connection
    yield conn
    conn.close()

@pytest.fixture(autouse=True)
def mock_env_vars(monkeypatch):
    monkeypatch.setenv("STRAVA_CLIENT_ID", "mock_id")
    monkeypatch.setenv("STRAVA_CLIENT_SECRET", "mock_secret")
    monkeypatch.setenv("STRAVA_REFRESH_TOKEN", "mock_token")
```

- [ ] **Step 5: Commit setup**

```bash
git add requirements.txt tests/
git commit -m "test: setup testing environment and directory structure"
```

---

### Task 2: Refactor `app.py` and `database.py` for Testability

**Files:**
- Modify: `database.py`
- Modify: `app.py`

- [ ] **Step 1: Update `database.py` to support connection injection**

```python
def init_db(conn=None):
    if conn is None:
        conn = sqlite3.connect(os.getenv("CYCLING_DB_PATH", "cycling_data.db"))
    # ... rest of schema creation ...
```

- [ ] **Step 2: Update `app.py` to use environment variable for DB path**

```python
def load_data():
    db_path = os.getenv("CYCLING_DB_PATH", "cycling_data.db")
    conn = sqlite3.connect(db_path)
    # ... rest of load_data ...
```

- [ ] **Step 3: Commit refactor**

```bash
git add app.py database.py
git commit -m "refactor: allow database path override via environment variable"
```

---

### Task 3: Unit Tests for Physics Engine (TDD)

**Files:**
- Create: `tests/unit/test_physics.py`

- [ ] **Step 1: Write failing test for `calculate_virtual_power`**

```python
from physics import PhysicsEngine

def test_calculate_virtual_power_flat():
    engine = PhysicsEngine()
    # 100kg total, 10m/s (~36km/h), 0% grade, CdA 0.3, Crr 0.005
    # Expected P_roll = 100 * 9.81 * 10 * 0.005 = 49.05W
    # Expected P_aero = 0.5 * 1.225 * 0.3 * (10^2) * 10 = 183.75W
    # Total = 232.8W
    power = engine.calculate_virtual_power(10.0, 0.0, 100.0, 0.3, 0.005)
    assert round(power, 1) == 232.8
```

- [ ] **Step 2: Run test and verify failure**

Run: `pytest tests/unit/test_physics.py`

- [ ] **Step 3: Verify implementation in `physics.py` matches math**
(Already implemented, but this step confirms it works as expected)

- [ ] **Step 4: Commit unit tests**

```bash
git add tests/unit/test_physics.py
git commit -m "test: add unit tests for physics engine"
```

---

### Task 4: Integration Tests for Sync & Weather (Mocking)

**Files:**
- Create: `tests/integration/test_sync.py`

- [ ] **Step 1: Write test with `responses` for Strava Sync**

```python
import responses
from sync import SyncManager
import sqlite3

@responses.activate
def test_sync_activities(db_conn):
    # Mock Strava Token Exchange
    responses.add(responses.POST, "https://www.strava.com/oauth/token",
                  json={"access_token": "abc", "expires_at": 1999999999}, status=200)
    
    # Mock Strava Activities List
    responses.add(responses.GET, "https://www.strava.com/api/v3/athlete/activities",
                  json=[{"id": 123, "name": "Morning Ride", "distance": 10000}], status=200)
    
    sm = SyncManager(db_conn) # Assuming we update SyncManager to take a conn
    sm.sync_activities()
    
    cursor = db_conn.cursor()
    cursor.execute("SELECT name FROM activities WHERE activity_id=123")
    assert cursor.fetchone()[0] == "Morning Ride"
```

- [ ] **Step 2: Run and verify**

Run: `pytest tests/integration/test_sync.py`

- [ ] **Step 3: Commit integration tests**

```bash
git add tests/integration/test_sync.py
git commit -m "test: add integration tests for Strava sync with mocking"
```

---

### Task 5: E2E Tests with Playwright

**Files:**
- Create: `tests/e2e/test_dashboard.py`

- [ ] **Step 1: Write Playwright test for Dashboard Load**

```python
import pytest
from playwright.sync_api import Page, expect
import subprocess
import time
import os

@pytest.fixture(scope="module", autouse=True)
def streamlit_server():
    # Setup test DB
    os.environ["CYCLING_DB_PATH"] = "test_cycling_data.db"
    # Run init_db or copy a gold set
    # ...
    proc = subprocess.Popen(["streamlit", "run", "app.py", "--server.port", "8501", "--server.headless", "true"])
    time.sleep(5) # Wait for startup
    yield
    proc.terminate()

def test_dashboard_title(page: Page):
    page.goto("http://localhost:8501")
    expect(page).to_have_title("Cycling Performance Dashboard")
    expect(page.get_by_text("Cycling Performance & Wind-Impact Dashboard")).to_be_visible()
```

- [ ] **Step 2: Install Playwright browsers**

Run: `playwright install chromium`

- [ ] **Step 3: Run E2E tests**

Run: `pytest tests/e2e/test_dashboard.py`

- [ ] **Step 4: Commit E2E tests**

```bash
git add tests/e2e/test_dashboard.py
git commit -m "test: add E2E tests for Streamlit dashboard"
```

---

### Task 6: GitHub Actions CI Configuration

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Define CI workflow**

```yaml
name: CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
      - name: Install Playwright
        run: playwright install --with-deps chromium
      - name: Run Tests
        run: pytest --cov=.
```

- [ ] **Step 2: Commit and push CI config**

```bash
git add .github/workflows/ci.yml
git commit -m "ci: add GitHub Actions workflow for automated testing"
```
