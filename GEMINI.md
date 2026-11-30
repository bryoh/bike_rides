# Project: Bike Rides Analysis Dashboard

A Python-based Streamlit application for analyzing Strava cycling data, focusing on power estimation, fatigue tracking, and wind impact for road cycling.

## Project Overview
This project provides an interactive dashboard to visualize and analyze cycling performance over a three-year period. It uses a physics-based model to estimate wattage (virtual power) for riders without power meters and tracks training load using heart rate data.

### Key Technologies
- **Python 3.10+**
- **Streamlit**: Dashboard and UI.
- **SQLite**: Local data caching.
- **Stravalib**: Strava API integration.
- **Open-Meteo**: Historical weather data.
- **Plotly**: Data visualization.
- **Pandas/NumPy/SciPy**: Data processing and physics calculations.

### Architecture
- `app.py`: Main Streamlit dashboard interface and visualization logic.
- `auth.py`: Handles Strava OAuth2 flow and token management.
- `database.py`: Manages the SQLite schema and migrations.
- `physics.py`: Core physics engine (power estimation) and fatigue models (TRIMP, CTL/ATL/TSB).
- `sync.py`: Fetches activities and segment efforts from Strava API.
- `weather.py`: Integrates historical weather data for wind analysis.

## Docker Deployment

### Prerequisites
- Docker and Docker Compose installed.
- **Initial Authentication**: Run `python3 auth.py` locally first to generate `tokens.json`.

### Building and Running
1.  **Build and Start**:
    ```bash
    docker compose up --build -d
    ```
2.  **Access**: Open [http://localhost:18502](http://localhost:18502).

### Stopping
```bash
docker compose down
```

### Setup
1.  **Create a Virtual Environment** (using `virtualenvwrapper`):
    ```bash
    mkvirtualenv bike-rides
    # Or if already created:
    workon bike-rides
    ```
2.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
3.  **Initialize the database**:
    ```bash
    python3 database.py
    ```

### Data Synchronization
1.  **Initial Authentication**: Run `auth.py` and follow the browser prompts to authorize the app.
    ```bash
    python3 auth.py
    ```
2.  **Sync Data**: Fetch activities and weather data.
    ```bash
    python3 sync.py
    python3 weather.py
    ```

### Running the Dashboard
Start the Streamlit application:
```bash
streamlit run app.py
```

## Development Conventions

### Physics & Modeling
- **Virtual Power**: Uses $P_{gravity} + P_{rolling} + P_{aero}$ model.
- **Constants**: Default Total System Weight (102kg), CdA (0.35), and Crr (0.005) are configurable in the dashboard sidebar.
- **Fatigue Tracking**: Uses TRIMP (Training Impulse) based on Heart Rate Reserve (HRR). Implements CTL (42-day), ATL (7-day), and TSB ($CTL - ATL$).

### Data Management
- **Local Cache**: All data is cached in `cycling_data.db` to stay within API rate limits.
- **Filtering**: Only road rides (Type: `Ride` or `VirtualRide`) longer than 5 miles (8046m) are analyzed.
- **Climbs**: Only segments with an average grade > 3% are prioritized for deep analysis.

### Coding Style
- Modular logic: Physics and weather calculations are decoupled from the UI.
- Type hinting is encouraged for new modules.
- Error handling for API rate limits and missing data (e.g., HR imputation).

## Key Files
- `app.py`: The entry point for the dashboard.
- `physics.py`: Contains `PhysicsEngine` and `FatigueModel` classes.
- `sync.py`: Handles incremental and backfill data fetching.
- `weather.py`: `WeatherManager` for fetching and caching historical wind data.
- `cycling_data.db`: SQLite database (auto-generated).
- `tokens.json`: Strava OAuth tokens (auto-generated, git-ignored).
