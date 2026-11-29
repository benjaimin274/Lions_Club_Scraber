# ISSUE-005: Secure Home-Server Hosting & Remote Access

**User Story:** As a user, I want to host the app on my home server and access it easily from any device anywhere, with security hardening so malicious attackers cannot abuse the server or home network.

**Requires Automated Tests:** Yes
**Test justification:** Rate limiting, TTL response caching, and strict CORS/input validation prevent upstream scraping abuse (SSRF/DDoS amplification) when exposed to the internet.

## Acceptance Criteria
- [ ] Add production `Dockerfile` (multi-stage: build `frontend/dist`, run FastAPI + static frontend as a **non-root** user) and `docker-compose.yml`.
- [ ] Serve built `frontend/dist` from FastAPI (or reverse proxy) on a single origin so no dev-server ports are exposed.
- [ ] Add **API rate limiting** and **in-memory TTL caching** (e.g. 10 min) on `/api/calendar` and `/api/check/*` to prevent scraping amplification/abuse.
- [ ] Add security hardening: configurable `ALLOWED_ORIGINS` in `.env`, security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`), and bind app to `127.0.0.1` behind a tunnel/reverse proxy.
- [ ] Document zero-port-forwarding remote access setup in `README.md` using **Cloudflare Tunnel (`cloudflared`)** (HTTPS + optional Cloudflare Access login) or **Tailscale** so the home IP/router ports stay closed.

## Test Scenarios (3–8)
1. Repeated calls to `/api/check/all` within TTL return cached results without re-scraping upstream.
2. Exceeding the rate limit returns `429 Too Many Requests`.
3. Responses include security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`).
4. CORS rejects disallowed origins when `ALLOWED_ORIGINS` is restricted.

**Affected Files:** `Dockerfile`, `docker-compose.yml`, `backend/main.py`, `backend/config.py`, `README.md`, `tests/test_security.py`
**Status:** Ready for Test Writer
