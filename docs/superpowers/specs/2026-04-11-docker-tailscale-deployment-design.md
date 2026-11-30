# Design Spec: Dockerized Tailscale Deployment for Bike Rides Dashboard

**Date:** 2026-04-11  
**Project:** Bike Rides Performance Dashboard  
**Status:** Design Phase (Pending Review)

## 1. Goal
Deploy the Bike Rides Streamlit dashboard to a private VPS for personal use. The application must be accessible over a private network only (Tailscale), ensuring that no sensitive cycling data or API access points are exposed to the public internet.

## 2. Architecture
The deployment uses a **Tailscale Sidecar Container** pattern in Docker Compose.

### 2.1 Networking
- **Sidecar Gateway:** A dedicated `tailscale` container joins the user's Tailnet using an Auth Key.
- **Application Isolation:** The `bike-rides-app` container uses `network_mode: service:tailscale`. It shares the `tailscale` container's network namespace.
- **Exposure:** No ports are mapped to the VPS host IP (`0.0.0.0`). The Streamlit app (port 8501) is only visible inside the Tailnet.

### 2.2 Components
- **Tailscale Service:**
  - Image: `tailscale/tailscale:latest`
  - Environment: `TS_AUTHKEY` (from `.env`), `TS_STATE_DIR=/var/lib/tailscale`
  - Volumes: `tailscale-data:/var/lib/tailscale`
- **Bike-Rides Service:**
  - Build: Root `Dockerfile` (Python 3.10-slim)
  - Network: `network_mode: service:tailscale`
  - Volumes: `./cycling_data.db:/app/cycling_data.db`, `./tokens.json:/app/tokens.json`
  - Env File: `.env`

## 3. Data Persistence & Security
- **SQLite DB:** Mapped to a host volume to persist activity and weather data across container restarts and updates.
- **Strava Tokens:** Mapped to a host volume. Initial authentication (`auth.py`) should be performed locally, then `tokens.json` is uploaded to the VPS.
- **Secrets:** `STRAVA_CLIENT_ID`, `STRAVA_CLIENT_SECRET`, and `TS_AUTHKEY` are managed via the `.env` file, which is NOT committed to source control.

## 4. Deployment Flow
1. **Local Prep:**
   - Run `python3 auth.py` locally to generate `tokens.json`.
   - Update `.env` with a `TS_AUTHKEY` from the Tailscale Admin Console.
2. **VPS Setup:**
   - Clone/Sync repo files to the VPS (excluding `.git` and `.venv`).
   - Ensure `cycling_data.db` and `tokens.json` are present in the app root.
3. **Execution:**
   - Run `docker compose up -d`.
4. **Access:**
   - Connect to the dashboard via `http://bike-rides-app:8501` (using MagicDNS) or the container's Tailscale IP.

## 5. Success Criteria
- [ ] Container starts and joins the Tailnet successfully.
- [ ] Streamlit dashboard is accessible from any Tailscale-connected device.
- [ ] Data persists when the container is stopped and restarted.
- [ ] `lsof -i :8501` on the VPS host confirms no port is exposed publicly.
