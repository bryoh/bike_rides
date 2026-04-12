# bike_rides

  > You will act as an expert Python developer, data scientist, and performance cycling coach specializing in the Strava API and physics-based athletic models. My goal is to build an interactive Streamlit
  dashboard to analyze the last three years of my cycling data, specifically focusing on road climb performance, fatigue tracking, speed improvement, and wind impact.
  >
  > I use a Garmin heart rate monitor, cadence sensor, and speed sensor, but I do not have a power meter. Therefore, our analysis must include:
  > 1. Heart-Rate-Based Fatigue Tracking: Using models like TRIMP (Training Impulse) or HR-TSS to calculate CTL (Chronic Training Load), ATL (Acute Training Load), and TSB (Training Stress Balance). The
  plan must include a strategy for handling gaps in heart rate data over the 3-year period (e.g., via data imputation or estimated effort).
  > 2. Virtual Power Estimation (Road Only): Developing a physics-based model to estimate wattage for road cycling. We will use a Total System Weight of 102kg (90kg body weight + 12kg bike/gear) and
  calculate power based on speed, grade, and wind resistance, assuming a consistent rolling resistance (Crr) for road surfaces.
  > 3. Environmental Integration (Wind Analysis): Selecting a weather API with a robust free tier for historical data (e.g., Open-Meteo or Visual Crossing). The model must calculate the effective wind
  component (headwind/tailwind) by comparing the segment's bearing to the wind direction at the time of the effort.
  > 4. Activity Filtering: Focus specifically on rides longer than 5 miles to ensure the analysis targets meaningful training efforts.
  >
  > Before we write any implementation code, provide a comprehensive project plan. This plan should include:
  > 1. Authentication & Environment: Securely managing the OAuth2 flow using a .env file for client secrets and tokens, including a robust token refresh mechanism for long-term use.
  > 2. Data Acquisition & Storage: A strategy for fetching three years of activity and segment effort data. Propose a local database schema (e.g., SQLite) to cache this data to avoid API rate limits and
  handle incremental updates for new rides.
  > 3. Configuration & Constants: A strategy for a configuration file (or dashboard sidebar) to manage constants like rider weight, bike weight, rolling resistance (Crr), and aerodynamic drag (CdA).
  > 4. Favorite Climb Identification: A logic for the dashboard to automatically identify and prioritize my most frequent climbing segments for deep analysis.
  > 5. Streamlit Dashboard Architecture: A plan for building an interactive interface to visualize climbing trends, training load over time, and "wind-adjusted" virtual power on my top segments.
  > 6. Phased Execution Roadmap: A step-by-step guide from initial authentication to a fully functional dashboard.
  >
  > Please ensure the plan emphasizes modularity, data security, and the physics of cycling.
  >
  > Communication Style Reference:
  > - "I want to start working with the strava api to have a better understanding of my ride."
  > - "First I'd like you to help me plan before executing any code."
  > - "I have the api client secrets and tokens which need to be in a .env"
  > - "I will primarily use python for this"
  > - "I want to analyse segment performance. Track fatigue, improve speed, check wind impact."
  > - "I have a cadence meter, heart rate monitor from garmin which also measures speed. I'd like a dashboard. I've been riding for 5 years now but lets look at the last 3 years."
  > - "favourite segments. I'm more interested in climbs. I've never used streamlit but I'm open to it. I dont have an api key."
  > - "I'm 90kg, bike and gear is about 11-13kg. Only road rides > 5 miles. Gaps in HR data exist. No what-if scenarios."
  Project Plan: Strava Performance & Wind-Impact Dashboard

  As your lead developer and coach, here is the technical blueprint for your cycling analysis platform.

  1. Authentication & Security
   * Mechanism: We will use the stravalib Python library to handle the OAuth2 flow.
   * Token Persistence: Since Strava tokens expire every 6 hours, we will implement a TokenManager class. It will store the access_token, refresh_token, and expires_at in a local tokens.json (ignored by
     git).
   * Environment: A .env file will hold STRAVA_CLIENT_ID and STRAVA_CLIENT_SECRET.

  2. Data Architecture (The "Vault")
  To avoid hitting Strava's rate limits (100 requests per 15 mins) and the weather API limits, we will use SQLite.
   * Table: Activities: Metadata for rides > 5 miles (ID, date, distance, total elevation, avg HR).
   * Table: Segment_Efforts: Detailed data for every time you've crossed a "climb" segment.
   * Table: Weather_Cache: Stores wind speed/direction for specific coordinates and timestamps to prevent redundant API calls.
   * Sync Logic: A script will perform a "Backfill" (last 3 years) on the first run and "Incremental" updates (last 30 days) thereafter.

  3. Physics & Performance Modeling
   * Virtual Power ($P_{total}$): We will calculate $P_{gravity} + P_{rolling} + P_{aero}$.
       * $P_{gravity} = m \cdot g \cdot v \cdot \text{grade}$
       * $P_{aero} = 0.5 \cdot CdA \cdot \rho \cdot (v_{bike} + v_{wind\_comp})^2 \cdot (v_{bike} + v_{wind\_comp})$
   * Effective Wind: We will use the Haversine formula to calculate the bearing between the start and end GPS coordinates of a segment. We will then calculate the cosine of the difference between the
     segment bearing and the wind bearing to determine the headwind/tailwind penalty.
   * Fatigue (The Impulse-Response Model):
       * We will use TRIMP (Training Impulse). For gaps in HR data, we will use a "Relative Perceived Exertion" (RPE) proxy based on your historical Power-to-HR ratio for similar elevation profiles.
       * CTL (Fitness): 42-day rolling weighted average.
       * ATL (Fatigue): 7-day rolling weighted average.
       * TSB (Form): $CTL - ATL$.

  4. Environmental Data
   * Provider: Open-Meteo Historical API. It is free for non-commercial use, requires no API key, and provides hourly historical wind data based on lat/long.
   * Interpolation: We will fetch the weather for the hour of your ride and apply it to all segments within that activity.

  5. Streamlit Dashboard Layout
   * Sidebar: Inputs for "Total System Weight" (defaulting to 102kg), "CdA" (Aerodynamic drag slider), and "Crr" (Rolling resistance).
   * Tab 1: Training Load: A multi-axis line chart showing Fitness (CTL), Fatigue (ATL), and Form (TSB) over the 3-year period.
   * Tab 2: Segment Analysis: A dropdown to select from your "Most Frequent Climbs." This will show a scatter plot of Speed vs. Wind-Adjusted Power to visualize if you are getting faster for the same
     effort.
   * Tab 3: Ride Log: A searchable table of all road rides > 5 miles.

  6. Phased Execution Roadmap
   1. Phase 1 (Setup): Create the .env, initialize SQLite, and complete the OAuth2 handshake.
   2. Phase 2 (The Big Sync): Download 3 years of activity headers and filter for road rides > 5 miles.
   3. Phase 3 (Climb Mining): Identify your top 10 most-ridden climbing segments and fetch all historical efforts for them.
   4. Phase 4 (The Physics Engine): Implement the Virtual Power and TRIMP logic; integrate Open-Meteo data.
   5. Phase 5 (Dashboard): Build the Streamlit interface and visualization charts.

  Next Step: Once you are ready, we will begin Phase 1 by setting up the authentication script.

## Production Deployment (Docker + Tailscale)

This app is designed to run privately on your own VPS via Tailscale.

### 1. Initial Setup
1. Authenticate locally: `python3 auth.py`.
2. Get a Tailscale Auth Key (reusable) from the Tailscale Admin Console.
3. Update your `.env` with `TS_AUTHKEY`.

### 2. Deploy
```bash
docker compose up -d
```

### 3. Access
The app will be available on your Tailnet at `http://bike-rides-app:8501`.

