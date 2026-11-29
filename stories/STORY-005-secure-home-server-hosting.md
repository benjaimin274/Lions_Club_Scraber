# STORY-005: Secure Home-Server Hosting & Remote Access

**User Story:** As a home-server owner with 3 active users (and another private service already running on the host via Tailscale), I want to host the Lions Club Adventskalender in a hardened Docker sandbox and expose it safely via a simple public HTTPS URL (without requiring users to install a VPN client and without opening router ports), protected against bots, scraping amplification, container escape, and lateral movement into my home network.

## Architectural Decisions (Confirmed with User)
1. **Dual Tunnel Support via Docker Compose Profiles (Zero Router Port Forwarding):**
   - Prepare **both** tunnel options as opt-in Docker Compose profiles (`--profile cloudflare` and `--profile funnel`) on an isolated Docker network so the host's existing Tailscale daemon and private services remain 100% untouched:
     - **Profile `cloudflare`:** `cloudflare/cloudflared` container (`tunnel --no-autoupdate run` via `TUNNEL_TOKEN`) routing to `http://app:8000`.
     - **Profile `funnel`:** Isolated `tailscale/tailscale` container (`TS_AUTHKEY` + declarative `TS_SERVE_CONFIG` forwarding public `https://<node>.<tailnet>.ts.net` to `http://app:8000`), isolated with its own node/tag so no other host ports or Tailscale services are exposed.
   - Default local binding of the app container is `127.0.0.1:8000:8000` (never `0.0.0.0`).
2. **Optional App Password (`APP_PASSWORD` in `.env`, HTTP Basic Auth):**
   - When `APP_PASSWORD` is non-empty, require HTTP Basic Auth (verified via constant-time `secrets.compare_digest`; optional `APP_USERNAME` defaulting to `adventskalender`, accepting any username or the configured username when set — verify cleanly with standard `HTTPBasic` / middleware so mobile browsers save credentials once).
   - Keep `GET /api/health` unauthenticated (returning minimal `{"status": "ok"}`) so Docker healthchecks always work.
   - When `APP_PASSWORD` is empty/unset, allow open access without authentication prompt.
3. **Backend & Scraper Hardening (FastAPI):**
   - **Single-origin production serving:** Serve built `frontend/dist` from FastAPI when `frontend/dist` exists (without shadowing `/api/*`), and disable `/docs`, `/redoc`, `/openapi.json` unless `ENABLE_DOCS=true`.
   - **In-memory TTL Cache + Thread Lock:** Cache `/api/calendar`, `/api/check/day/{day}`, and `/api/check/all` (`CACHE_TTL_SECONDS`, default `600`) with a lock to prevent upstream scraping amplification/stampedes against `lionshorbsulz.de`.
   - **Per-IP Sliding-Window Rate Limiting:** Limit `/api/*` requests (`RATE_LIMIT_PER_MINUTE`, default `30`), returning `429 Too Many Requests` with `Retry-After`. Only trust `CF-Connecting-IP` / `X-Forwarded-For` when `TRUST_PROXY_HEADERS=true`.
   - **SSRF / Upstream Host Allowlist:** Ensure scraper only fetches `https://` URLs whose hostname matches `ALLOWED_SCRAPE_HOSTS` (default `lionshorbsulz.de,www.lionshorbsulz.de`) and rejects redirects to disallowed hosts.
   - **Security Headers & Strict CORS:** Configurable `ALLOWED_ORIGINS` in `.env`, plus `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`, and `X-Robots-Tag: noindex, nofollow`.
4. **Hardened Docker Sandbox & Lean Dependencies:**
   - Prune unused legacy Streamlit packages from `requirements.txt` to shrink attack surface and image size.
   - Add `.dockerignore` (never copy `.env`, `.venv`, `node_modules`, `.git`, `tests` into image).
   - Add multi-stage `Dockerfile` (`node:22-alpine` frontend build -> `python:3.12-slim` runtime running as unprivileged user `10001:10001`, `--no-server-header`).
   - Harden `docker-compose.yml` with `user: "10001:10001"`, `read_only: true`, `tmpfs` (`/tmp:rw,noexec,nosuid,size=32m`), `cap_drop: ["ALL"]`, `security_opt: ["no-new-privileges:true"]`, resource/PID limits (`mem_limit: 256m`, `cpus: 0.5`, `pids_limit: 64`), and zero host filesystem mounts.
5. **Documentation (`README.md` & `.env.example`):**
   - Update `.env.example` with all new security/tunnel variables and clear comments.
   - Write a clear German `README.md` documenting the Defense-in-Depth security architecture and step-by-step setup for both **Tailscale Funnel Sidecar** (isolated from existing host Tailscale) and **Cloudflare Tunnel**.
