# ISSUE-006: Hardened Docker Sandbox, Dual Tunnel Profiles & German Hosting Documentation

**Parent Story:** `stories/STORY-005-secure-home-server-hosting.md`
**Requires Automated Tests:** No
**Status:** Done

## Objective
Package the Lions Club Adventskalender into a minimal, non-root, read-only Docker sandbox with zero host filesystem mounts, opt-in Docker Compose profiles for both **Tailscale Funnel Sidecar** (100% isolated from any existing host Tailscale daemon) and **Cloudflare Tunnel**, pruned Python dependencies, updated `.env.example`, and a comprehensive German `README.md`.

## Acceptance Criteria

### 1. Prune Unused Legacy Dependencies (`requirements.txt`)
- [x] Remove unused legacy Streamlit-era packages (`altair`, `blinker`, `cachetools`, `gitdb`, `GitPython`, `Jinja2`, `jsonschema`, `jsonschema-specifications`, `MarkupSafe`, `narwhals`, `pillow`, `protobuf`, `pyarrow`, `pydeck`, `referencing`, `rpds-py`, `smmap`, `tenacity`, `toml`, `tornado`, `watchdog`) to shrink image size and dependency attack surface.
- [x] Retain required runtime and test dependencies (`fastapi`, `uvicorn[standard]`, `requests`, `beautifulsoup4`, `lxml` for `pandas.read_html`, `pandas`, `python-dotenv`, `pytest`, `httpx`, and their required transitive pins if needed) so both the container build and local `pytest` runs continue to work cleanly.

### 2. `.dockerignore` & Multi-Stage Non-Root `Dockerfile`
- [x] Create `.dockerignore` excluding `.env`, `.env.*`, `.git`, `.gitignore`, `.venv`, `venv`, `__pycache__`, `.pytest_cache`, `node_modules`, `frontend/node_modules`, `frontend/dist`, `tests`, `stories`, `issues`, and editor/OS temp files so secrets and dev artifacts never enter build context or layers.
- [x] Verify that the frontend production build uses same-origin `/api` requests when `VITE_API_BASE_URL` is unset/empty (adjusting `frontend/src/` API base fallback only if it hardcodes `http://localhost:8000` in production builds).
- [x] Create a multi-stage `Dockerfile`:
  - **Stage 1 (`node:22-alpine`):** install frontend dependencies (`npm ci`) and build `frontend/dist` (`npm run build`).
  - **Stage 2 (`python:3.12-slim`):** set `PYTHONDONTWRITEBYTECODE=1` and `PYTHONUNBUFFERED=1`, install `requirements.txt` with `--no-cache-dir`, create unprivileged UID/GID `10001:10001`, copy `backend/` and built `frontend/dist`, set `USER 10001:10001`, add a Python `urllib.request` `HEALTHCHECK` against `http://127.0.0.1:8000/api/health`, and start `uvicorn backend.main:app --host 0.0.0.0 --port 8000 --no-server-header`.

### 3. Hardened `docker-compose.yml` & Declarative Tailscale Funnel Config
- [x] Create `docker-compose.yml` using a dedicated internal Docker bridge network (`advent_net`) with zero host bind mounts on `app`:
  - **`app` service:**
    - `build: .`, `env_file: .env`, `ports: ["127.0.0.1:8000:8000"]` (never `0.0.0.0`)
    - `user: "10001:10001"`, `read_only: true`, `tmpfs: ["/tmp:rw,noexec,nosuid,size=32m"]`
    - `cap_drop: ["ALL"]`, `security_opt: ["no-new-privileges:true"]`
    - `mem_limit: 256m`, `cpus: 0.5`, `pids_limit: 64`, `restart: unless-stopped`
  - **Profile `cloudflare` (`cloudflared` service):**
    - `profiles: ["cloudflare"]`, `image: cloudflare/cloudflared:latest`, `command: tunnel --no-autoupdate run`, `environment` passing `TUNNEL_TOKEN=${TUNNEL_TOKEN:-}`, `depends_on` healthy `app`, hardened (`read_only: true`, `cap_drop: ["ALL"]`, `security_opt: ["no-new-privileges:true"]`, `mem_limit: 128m`, `pids_limit: 64`, `restart: unless-stopped`) on `advent_net`.
  - **Profile `funnel` (`tailscale-funnel` service + `deploy/tailscale/funnel.json`):**
    - `profiles: ["funnel"]`, `image: tailscale/tailscale:stable`, running in isolated userspace networking (`TS_USERSPACE=true`) on `advent_net` — **never** `network_mode: host` and **never** mounting the host's Tailscale socket/state, keeping the host's existing Tailscale daemon and private services completely untouched.
    - Uses `TS_AUTHKEY=${TS_AUTHKEY:-}`, `TS_HOSTNAME=${TS_HOSTNAME:-adventskalender}`, `TS_STATE_DIR=/var/lib/tailscale` backed by a named Docker volume (`tailscale_funnel_state`), and read-only directory mount `./deploy/tailscale:/config:ro` with `TS_SERVE_CONFIG=/config/funnel.json` (`deploy/tailscale/funnel.json` forwarding public HTTPS `${TS_CERT_DOMAIN}:443` to `http://app:8000` with `AllowFunnel: true`), plus `security_opt: ["no-new-privileges:true"]`, `mem_limit: 256m`, `pids_limit: 64`, `restart: unless-stopped` (no `NET_ADMIN` or `/dev/net/tun` required thanks to `TS_USERSPACE=true`).

### 4. Configuration Template (`.env.example`) & German Documentation (`README.md`)
- [x] Update `.env.example` with clear comments and safe defaults for all scraper, security (`APP_PASSWORD`, `APP_USERNAME`, `CACHE_TTL_SECONDS`, `RATE_LIMIT_PER_MINUTE`, `TRUST_PROXY_HEADERS`, `ALLOWED_ORIGINS`, `ALLOWED_SCRAPE_HOSTS`, `ENABLE_DOCS`), and optional tunnel (`TUNNEL_TOKEN`, `TS_AUTHKEY`, `TS_HOSTNAME`) settings.
- [x] Write a clear, well-structured German `README.md` covering:
  1. Projektüberblick & lokale Entwicklung (Backend + Frontend + Tests).
  2. **Defense-in-Depth Sicherheitsarchitektur** (Warum Heimnetzwerk & bestehende private Tailscale-Dienste geschützt bleiben: keine Router-Portfreigabe, `127.0.0.1`-Bindung, Read-Only-Container ohne Linux-Capabilities als User `10001`, Ressourcen-/PID-Limits, optionales `APP_PASSWORD` HTTP Basic Auth, TTL-Cache gegen Scraping-Amplification, Per-IP Rate-Limiting inkl. `TRUST_PROXY_HEADERS=true` hinter dem Tunnel, SSRF-Host-Allowlist, Security-Header).
  3. **Option A: Öffentliches Hosting via isoliertem Tailscale Funnel Sidecar (`docker compose --profile funnel up -d --build`)** — Schritt-für-Schritt-Anleitung (MagicDNS & HTTPS aktivieren, isoliertes ACL-Tag z. B. `tag:adventskalender-funnel` + Funnel-NodeAttr damit bestehende Host-Tailscale-Services strikt getrennt bleiben, Auth-Key erstellen, `.env` konfigurieren, starten & prüfen).
  4. **Option B: Öffentliches Hosting via Cloudflare Tunnel (`docker compose --profile cloudflare up -d --build`)** — Schritt-für-Schritt-Anleitung (Zero-Trust-Tunnel anlegen, Public Hostname auf `http://app:8000` zeigen lassen, `TUNNEL_TOKEN` + `ALLOWED_ORIGINS` + `TRUST_PROXY_HEADERS=true` + `APP_PASSWORD` setzen, starten & prüfen).

## Definition of Done & Affected Files
- **Affected files:**
  - `requirements.txt`
  - `.dockerignore`
  - `Dockerfile`
  - `docker-compose.yml`
  - `deploy/tailscale/funnel.json`
  - `.env.example`
  - `README.md`
  - (Verified no change needed: `frontend/src/api/client.ts` already uses same-origin `/api/...` paths)
- Existing automated test suite continues to pass after `requirements.txt` cleanup, and Docker / Compose configuration is syntactically valid and self-contained.

## Resolution Notes
- Removed 21 unused legacy Streamlit dependencies from `requirements.txt`; kept all runtime/test dependencies and required transitive pins.
- Verified `frontend/src/api/client.ts` already issues same-origin `/api/...` requests.
- Created `.dockerignore`, multi-stage non-root `Dockerfile` (`node:22-alpine` -> `python:3.12-slim`, UID/GID `10001:10001`, `--no-server-header`, `urllib.request` `HEALTHCHECK`), `deploy/tailscale/funnel.json`, hardened `docker-compose.yml` (with `cloudflare` and `funnel` profiles), updated `.env.example`, and German `README.md`.
- Verified with `pytest tests/ -v` (18 passed), `npm --prefix frontend run build`, `python -m json.tool deploy/tailscale/funnel.json`, and `docker compose --profile funnel --profile cloudflare config -q` (using temporary `.env` copied from `.env.example` and removed afterwards).
