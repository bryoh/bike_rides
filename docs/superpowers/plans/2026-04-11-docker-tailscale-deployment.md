# Dockerized Tailscale Deployment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deploy the Bike Rides Streamlit dashboard securely via Tailscale using a Docker Compose sidecar pattern.

**Architecture:** A `tailscale` container acts as a network gateway, and the `bike-rides` app container joins its network namespace (`network_mode: service:tailscale`), making it accessible only via the private Tailnet.

**Tech Stack:** Docker, Docker Compose, Tailscale, Streamlit.

---

### Task 1: Environment Configuration

**Files:**
- Create: `.env.example`
- Modify: `.env` (manual user action, skip in code)

- [ ] **Step 1: Create `.env.example`**

```env
STRAVA_CLIENT_ID=your_client_id
STRAVA_CLIENT_SECRET=your_client_secret
STRAVA_REDIRECT_URI=http://bike-rides-app:8501
TS_AUTHKEY=tskey-auth-your-key-here
```

- [ ] **Step 2: Commit**

```bash
git add .env.example
git commit -m "docs: add .env.example with Tailscale variables"
```

---

### Task 2: Configure Docker Compose for Tailscale Sidecar

**Files:**
- Modify: `docker-compose.yml`

- [ ] **Step 1: Update `docker-compose.yml` with Tailscale service**

```yaml
services:
  tailscale:
    image: tailscale/tailscale:latest
    container_name: tailscale-gateway
    hostname: bike-rides-app
    environment:
      - TS_AUTHKEY=${TS_AUTHKEY}
      - TS_STATE_DIR=/var/lib/tailscale
    volumes:
      - tailscale-data:/var/lib/tailscale
      - /dev/net/tun:/dev/net/tun
    cap_add:
      - NET_ADMIN
      - SYS_MODULE
    restart: always

  bike-rides:
    build: .
    container_name: bike-rides-app
    network_mode: service:tailscale
    depends_on:
      - tailscale
    env_file:
      - .env
    volumes:
      - ./cycling_data.db:/app/cycling_data.db
      - ./tokens.json:/app/tokens.json
    restart: unless-stopped

volumes:
  tailscale-data:
```

- [ ] **Step 2: Run a configuration check**

Run: `docker compose config`
Expected: Valid YAML output showing the merged services.

- [ ] **Step 3: Commit**

```bash
git add docker-compose.yml
git commit -m "feat: implement tailscale sidecar in docker-compose"
```

---

### Task 3: Finalize Dockerfile & Build Check

**Files:**
- Modify: `Dockerfile` (verification)

- [ ] **Step 1: Ensure healthcheck is present in `Dockerfile`**

```dockerfile
# (Ensure this block is in your Dockerfile)
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health
```

- [ ] **Step 2: Build the image to verify no errors**

Run: `docker compose build`
Expected: Successful build without errors.

- [ ] **Step 3: Commit (if changes made)**

```bash
git add Dockerfile
git commit -m "chore: verify dockerfile build"
```

---

### Task 4: Documentation Update

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Update `README.md` with Docker deployment section**

```markdown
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
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: update README with production deployment guide"
```
