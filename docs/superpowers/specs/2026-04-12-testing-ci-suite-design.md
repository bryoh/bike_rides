# Testing Suite & CI Design Specification

## Overview
This document defines the architecture and strategy for the automated testing suite and Continuous Integration (CI) pipeline for the Bike Rides Dashboard. The goal is to ensure mathematical correctness of the physics engine, data integrity between Strava and the local database, and a functional UI.

## Testing Strategy
We adopt a **Layered Testing** approach to balance execution speed and system confidence.

### 1. Unit Testing (Logic Layer)
- **Scope:** Pure functions in `physics.py` and `physics.py` (FatigueModel).
- **Tool:** `pytest`.
- **Targets:**
    - `PhysicsEngine.calculate_virtual_power`: Verify W/kg calculations against known physics constants.
    - `FatigueModel.calculate_metrics`: Verify CTL/ATL/TSB trends using a synthetic 60-day impulse series.
    - `PhysicsEngine.calculate_bearing`: Verify direction calculation between lat/lng pairs.

### 2. Integration Testing (Data Layer)
- **Scope:** `database.py`, `sync.py`, and `weather.py`.
- **Tool:** `pytest` + `responses` (for HTTP mocking).
- **Database:** Uses **in-memory SQLite** (`sqlite:///:memory:`) for all integration tests.
- **Targets:**
    - `database.init_db`: Ensure schema creation is successful on a fresh connection.
    - `sync.SyncManager`: Mock Strava API responses and verify that records are correctly inserted/deduplicated in the database.
    - `weather.WeatherManager`: Mock Open-Meteo responses and verify that `wind_speed` and `wind_direction` are updated for existing segment efforts.

### 3. End-to-End (E2E) Testing (UI Layer)
- **Scope:** Full application flow in `app.py`.
- **Tool:** `Playwright` via `pytest-playwright`.
- **Mechanism:**
    - Refactor `app.py` to check for `CYCLING_DB_PATH` environment variable.
    - A pytest fixture will start the Streamlit server in a background process (`streamlit run app.py --server.port 8501`).
    - Tests will point the server to a temporary SQLite file pre-populated with "Gold Set" mock data.
- **Targets:**
    - Page load and tab navigation.
    - Sidebar interaction (sliders updating Chart/Map state).
    - Map rendering (checking for Leaflet/Folium containers).

## CI/CD Pipeline
The CI pipeline is implemented using **GitHub Actions**.

### Workflow: `ci.yml`
- **Triggers:**
    - Push to `main`.
    - Pull Request to `main`.
- **Jobs:**
    1. **`lint-and-typecheck`**:
        - Checks code style (e.g., `ruff` or `flake8`).
    2. **`unit-and-integration`**:
        - Runs `pytest tests/unit tests/integration`.
        - Generates coverage report.
    3. **`e2e`**:
        - Installs Playwright browsers.
        - Starts Streamlit.
        - Runs `pytest tests/e2e`.

## Mock Data Strategy
- **Static Fixtures:** JSON files representing typical Strava Activity and Segment Effort responses.
- **Dynamic Database:** A helper utility to generate a "Gold Set" database file with 1 year of synthetic data to test the YoY comparison charts.

## Infrastructure
- **Environment:** Linux (AArch64 / Ubuntu-latest for CI).
- **Secrets:** Mocked in CI; real Strava/Tailscale keys are only used in production.
