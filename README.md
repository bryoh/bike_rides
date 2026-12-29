# Bike Rides

A Streamlit dashboard for analyzing Strava cycling performance, tracking fitness and fatigue, and comparing climbing efforts with estimated wind-adjusted power.

![Cycling dashboard showing fitness, fatigue and form trends, weekly training load, and rider settings](docs/images/dashboard.png)

*Dashboard preview using synthetic ride data.*

## What you can do

- **Training Load:** View fitness (CTL), fatigue (ATL), form (TSB), weekly training impulse, and year-over-year fitness and distance charts.
- **Climb Analysis:** Explore frequently ridden climbs, estimated power, climbing speed, heart rate, wind conditions, and route maps.
- **Activity Log:** Browse ride dates, names, distance, elevation gain, and average heart rate.
- **Matched Rides:** Compare repeated routes using duration and estimated aerobic efficiency, and select a ride to view its GPS trace.

The sidebar controls resting and maximum heart rate, route matching sensitivity, total rider-and-bike weight, aerodynamic drag (CdA), and rolling resistance (Crr).

## Getting started

You need Python 3.10 or newer, a Strava account with cycling activities, and Strava API application credentials. Run the commands below from the project directory.

### 1. Install dependencies

```bash
git clone https://github.com/bryoh/bike_rides.git
cd bike_rides
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1` instead.

### 2. Configure Strava

Create an API application in your Strava account settings. For local use, set its authorization callback domain to `localhost` and create a `.env` file in the project root:

```dotenv
STRAVA_CLIENT_ID=your_client_id
STRAVA_CLIENT_SECRET=your_client_secret
STRAVA_REDIRECT_URI=http://localhost:8282
```

Use your own client ID and secret. The current Docker setup does not require a Tailscale auth key.

### 3. Authorize your account

```bash
python auth.py
```

Open the URL printed by the script, authorize access, and copy the `code` query parameter from the redirected browser URL into the terminal prompt. The script does not run a callback web server, so the browser may show a connection error after redirecting; you can still copy the code from its address bar.

Authorization is saved in `tokens.json`. Later syncs refresh expiring tokens automatically.

### 4. Import rides and weather

```bash
python database.py
python sync.py
python weather.py
```

Each sync reads activity headers from the last three years and imports segment efforts for up to ten activities without stored efforts. Run `python sync.py` again to process more activities, then rerun `python weather.py` to fill missing weather data. Activities without qualifying climbs may be checked again on later runs.

### 5. Open the dashboard

```bash
streamlit run app.py
```

Open `http://localhost:8501`. The **Fetch More Data (Next Batch)** button runs the sync and weather scripts and reloads the dashboard. Keep the terminal open while the app is running; press Ctrl+C to stop it.

## How it works

### Data collection and storage

`auth.py` handles Strava OAuth authorization and token refresh. `sync.py` stores `Ride` and `VirtualRide` activities of at least 8,046 metres and imports segment efforts for climbs with an average grade of at least 3%.

The app stores its data locally in `cycling_data.db`:

| Table | Contents |
| --- | --- |
| `activities` | Ride summaries, timing, heart rate, coordinates, and route polylines |
| `segments` | Climb names, distance, gradient, and elevation |
| `segment_efforts` | Individual attempts, timing, heart rate, and weather |
| `weather_cache` | Historical weather responses reused by location and timestamp |

`weather.py` looks up historical Open-Meteo wind and temperature for the activity's starting coordinates and the hour of each effort. Missing coordinates prevent weather enrichment for that effort. Wind data is an approximation of conditions along the climb.

### Fitness and fatigue

`physics.py` calculates training impulse (TRIMP) from ride duration and heart rate reserve. The dashboard fills missing heart rate with the median for the activity type, falling back to 140 bpm when no median is available.

Daily training impulse feeds exponential moving averages with 42-day and 7-day spans for fitness (CTL) and fatigue (ATL). Form (TSB) is fitness minus fatigue. Days without activities contribute zero training impulse.

### Power estimates and route comparisons

Virtual power combines gravitational, rolling resistance, and aerodynamic power using speed, gradient, total weight, CdA, Crr, and available wind data. Climb wind adjustment approximates direction using the activity's start and end coordinates. These values are model estimates rather than power-meter measurements.

Matched rides are grouped using overlap between rounded GPS points and a ride distance difference of at most 10%. Adjust the route match threshold in the sidebar to change the required overlap.

## Running with Docker

Complete local authorization and initialize the database first so `.env`, `tokens.json`, and `cycling_data.db` exist, then run:

```bash
docker compose up -d --build
```

Open `http://localhost:18502`. Compose mounts the database and token file so they persist across container replacements. The dashboard's sync button can import additional data inside the container.

```bash
docker compose logs -f bike-rides
docker compose down
```

The Compose file publishes port 18502 on all host interfaces. Restrict access through your host firewall or change the binding to `127.0.0.1:18502:8501` for access only from the host. See [TAILSCALE.md](TAILSCALE.md) for this installation's private HTTPS routing and recovery notes.

## Project files

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit interface, charts, maps, and route comparisons |
| `auth.py` | Strava authorization and token management |
| `database.py` | SQLite schema initialization and migrations |
| `sync.py` | Activity and climb effort imports |
| `weather.py` | Historical weather lookup and caching |
| `physics.py` | Power estimates and training load calculations |
| `tests/` | Unit, integration, and browser tests |

The dashboard and database manager accept `CYCLING_DB_PATH` to override the database location. The weather command uses `cycling_data.db` by default; its `WeatherManager` class accepts a custom path when used from Python.

## Tests

With the virtual environment activated:

```bash
python -m pytest tests/unit tests/integration
```

For browser tests, install Chromium and run the end-to-end suite:

```bash
python -m playwright install chromium
python -m pytest tests/e2e
```

The current browser fixture uses a fixed virtual environment path in `tests/e2e/test_dashboard.py`; update it for your checkout before running elsewhere. It starts Streamlit on port 8501, which must be available.

## Troubleshooting

- **No tokens found:** Run `python auth.py` from the project directory and complete authorization.
- **No activities found:** Run `python sync.py`. Only qualifying cycling activities in the last three years are imported.
- **Empty climb analysis or an indexing error:** Import more batches until there are qualifying climb efforts. The current climb view assumes at least one imported climb.
- **Rate limit reached:** Wait before retrying the sync; each run processes only a small batch of activity details.
- **Missing weather or route maps:** Check that the source activities include GPS coordinates and route polylines, then rerun sync and weather enrichment.

Keep `.env`, `tokens.json`, and ride databases private. They contain credentials or personal activity data and are excluded from Git. Back up the database and token file before replacing or moving your installation.

## License

This project is licensed under the [MIT License](LICENSE).

The license applies to the project source code. It does not grant rights to personal activity data, Strava content, or third-party data and services.
