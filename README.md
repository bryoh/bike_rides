# bike_rides

A Streamlit dashboard for analyzing Strava cycling performance, tracking fitness and fatigue, and exploring wind-adjusted climbing power.

![Cycling dashboard showing fitness, fatigue and form trends, weekly training load, and rider settings](docs/images/dashboard.png)

*Dashboard preview using synthetic ride data.*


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

See [TAILSCALE.md](TAILSCALE.md) for the current private HTTPS setup, startup instructions, and recovery details.
