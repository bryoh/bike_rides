# Private access through Tailscale

Configured 2026-10-09. The repositories remain independent. Both containers run Streamlit on internal port 8501.

| App | iPhone URL (Tailscale connected) | Local PC URL |
| --- | --- | --- |
| Yachat | https://bryoh-1.tail4ea1d2.ts.net:8501 | http://localhost:18501 |
| Bike Rides | https://bryoh-1.tail4ea1d2.ts.net:8502 | http://localhost:18502 |

Windows Tailscale Serve terminates HTTPS and proxies to Docker's loopback-only ports. Access is private to permitted tailnet devices; public Funnel is disabled. No application-specific Tailscale container is needed.

## Start and update

Run `docker compose up -d` from the appropriate project directory in Ubuntu:

- Yachat: `/home/bryo/zzz/friendly-barnacle/moneydashboard/yachat`
- Bike Rides: `/home/bryo/zzz/bike_rides`

Use `docker compose up -d --build` only when intentionally deploying source changes. The migration reused existing images, preserving the previous application versions.

Both apps use `restart: unless-stopped`. Windows Tailscale is an automatic service, and Serve is saved with `--bg`. Docker Desktop starts at Windows sign-in. After a PC reboot, sign in and wait for Docker Desktop to start. Power alone is insufficient before sign-in. The PC must remain awake, online, and connected to Tailscale. AC sleep is currently disabled.

## Restore the Windows HTTPS routes

Run in PowerShell:

```powershell
& 'C:\Program Files\Tailscale\tailscale.exe' serve --bg --https=8501 http://127.0.0.1:18501
& 'C:\Program Files\Tailscale\tailscale.exe' serve --bg --https=8502 http://127.0.0.1:18502
& 'C:\Program Files\Tailscale\tailscale.exe' serve status
```

The shared homepage is https://bryoh-1.tail4ea1d2.ts.net/. Additional routes now serve the homepage and media apps; see /home/bryo/zzz/home-hub/README.md. Do not use `serve reset`, which removes all routes.

## Verification and recovery

Append `/_stcore/health` to either URL; the expected response is `ok`. Both HTTPS homepages and WebSocket upgrades were verified from the former gateway's separate Tailscale identity before stopping it. Ubuntu's own direct route to the Windows Tailscale IP timed out; Windows and the gateway peer succeeded. An actual iPhone check remains necessary.

Pre-migration Compose and Serve configuration backups are in `/home/bryo/zzz/tailscale-migration-2026-10-09`. The old `tailscale-gateway` container is stopped, with restart disabled. Its state volume remains intact for recovery. It may appear as an orphan in Bike Rides Compose commands; this is intentional. Do not run volume pruning if you need this rollback state.

Bike Rides still uses its existing `cycling_data.db`, `tokens.json`, and `.env`. Yachat retains its original data and source mounts. No data volumes were deleted. The historical April deployment documentation describes the superseded sidecar setup.
