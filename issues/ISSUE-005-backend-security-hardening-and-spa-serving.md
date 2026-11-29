# ISSUE-005: Backend Security Hardening, Scraper SSRF Protection & Production SPA Serving

**Parent Story:** `stories/STORY-005-secure-home-server-hosting.md`
**Status:** Done
**Requires Automated Tests:** Yes
**Test File:** `tests/test_security.py`
**Test justification:** Bugs in HTTP Basic Auth, per-IP rate limiting, TTL scrape caching, or upstream SSRF/redirect host validation would silently expose unauthenticated data, permit scraping amplification against `lionshorbsulz.de`, or introduce SSRF vulnerabilities into the home network.

## Objective
Harden the FastAPI backend (`backend/config.py`, `backend/main.py`) and scraper (`backend/scraper.py`) for safe public exposure via a tunnel: add optional HTTP Basic Auth (`APP_PASSWORD`), thread-safe TTL scrape caching, per-IP sliding-window rate limiting, strict CORS & HTTP security headers, upstream HTTPS/hostname allowlist validation (including redirects), disabled OpenAPI docs by default, and single-origin serving of built `frontend/dist` assets.

## Acceptance Criteria

### 1. Security & Hosting Settings (`backend/config.py`)
- [x] Keep all existing `Settings` fields (`ticket_numbers`, `advent_year`, `base_tag_url`, `stop_url`, `max_pages`, `request_timeout`) in their current order and append new fields **with safe defaults** on `@dataclass(frozen=True) class Settings` so existing `Settings(...)` calls in `tests/test_api.py` and `tests/test_scraper.py` remain 100% compatible:
  - `app_password: str = ""` (`APP_PASSWORD`, default `""` — preserve exact password characters; empty string disables auth)
  - `app_username: str = ""` (`APP_USERNAME`, default `""` — when empty, accept any username if `app_password` matches; when non-empty, require matching username as well)
  - `cache_ttl_seconds: int = 600` (`CACHE_TTL_SECONDS`, default `600`; values `<= 0` disable caching)
  - `rate_limit_per_minute: int = 30` (`RATE_LIMIT_PER_MINUTE`, default `30`; values `<= 0` disable rate limiting)
  - `trust_proxy_headers: bool = False` (`TRUST_PROXY_HEADERS`, default `false`, truthy for `1`/`true`/`yes`/`on` case-insensitively)
  - `allowed_origins: list[str]` (`ALLOWED_ORIGINS`, comma-separated list, default `["http://localhost:5173"]`)
  - `allowed_scrape_hosts: tuple[str, ...]` (`ALLOWED_SCRAPE_HOSTS`, comma-separated lowercase hostnames, default `("lionshorbsulz.de", "www.lionshorbsulz.de")`)
  - `enable_docs: bool = False` (`ENABLE_DOCS`, default `false`)
- [x] Ensure `GET /api/config` preserves its existing response fields (`advent_year`, `ticket_numbers`, `base_tag_url`, `stop_url`, `max_pages`) and **never** exposes `app_password` or `app_username`.

### 2. Optional HTTP Basic Auth (`backend/main.py`)
- [x] Keep `GET /api/health` **unauthenticated** at all times (`200 {"status": "ok"}`) so container healthchecks work without credentials.
- [x] Allow CORS `OPTIONS` preflight requests through cleanly.
- [x] When `settings.app_password` is empty (`""`), allow open access to all routes without prompting for credentials.
- [x] When `settings.app_password` is non-empty, enforce HTTP Basic Auth across `/api/*` (except `/api/health`), `/`, static SPA routes, and docs routes:
  - Verify `password` (and `username` when `settings.app_username` is non-empty) using constant-time `secrets.compare_digest` on UTF-8 bytes.
  - Return `401 Unauthorized` with `WWW-Authenticate: Basic realm="Adventskalender"` on missing, malformed, or invalid credentials.
- [x] Resolve request-time settings in middleware via `app.dependency_overrides.get(get_settings, get_settings)()` so both `.env`/environment overrides and FastAPI `dependency_overrides` work seamlessly in tests.

### 3. In-Memory TTL Cache & Stampede Lock (`backend/main.py`)
- [x] Cache responses for `/api/calendar`, `/api/check/day/{day}` (including `/api/check/today` when delegating to `check_day`), and `/api/check/all` for `settings.cache_ttl_seconds` using `time.monotonic()` and a `threading.Lock` (double-checked locking so concurrent requests do not stampede `lionshorbsulz.de`).
- [x] Key cache entries by endpoint, parameters (e.g. `day`), relevant `Settings` scrape inputs (`advent_year`, `tuple(ticket_numbers)`, `base_tag_url`, `stop_url`, `max_pages`, `allowed_scrape_hosts`), and current scraper callable identities (`id(get_urls)`, `id(scrape_day)`, `id(scrape_all_days)`) so monkeypatched functions in `tests/test_api.py` never collide across tests while repeated requests using the same scraper/mock hit the cache.
- [x] Return defensive copies (`copy.deepcopy`) from the cache and expose a `clear_scrape_cache()` helper in `backend/main.py` for deterministic testing.

### 4. Per-IP Sliding-Window Rate Limiting (`backend/main.py`)
- [x] Enforce a 60-second sliding-window rate limit (`settings.rate_limit_per_minute`) per client IP on `/api/*` endpoints (excluding `/api/health`).
- [x] Determine client IP solely from `request.client.host` when `settings.trust_proxy_headers` is `False`; when `True`, prefer `CF-Connecting-IP`, then the first IP in `X-Forwarded-For`, falling back to `request.client.host`.
- [x] When the limit is exceeded, return `429 Too Many Requests` with a `Retry-After` header (integer seconds `>= 1`) and JSON error body.
- [x] Prune expired timestamps / stale IP buckets to bound memory usage, and expose a `reset_rate_limiter()` helper in `backend/main.py` for tests.

### 5. Security Headers, Strict CORS, Docs Toggle & Static SPA Serving (`backend/main.py`)
- [x] Provide a `create_app(settings: Settings | None = None, dist_dir: Path | None = None) -> FastAPI` factory and keep module-level `app = create_app()` for `uvicorn backend.main:app` and existing imports.
- [x] Disable `/docs`, `/redoc`, and `/openapi.json` (`docs_url=None, redoc_url=None, openapi_url=None`) unless `settings.enable_docs` is `True`.
- [x] Configure `CORSMiddleware` with `allow_origins=settings.allowed_origins` (instead of a hardcoded list).
- [x] Attach security headers on every response:
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `Permissions-Policy: camera=(), microphone=(), geolocation=()`
  - `X-Robots-Tag: noindex, nofollow`
- [x] When `dist_dir` (default `<repo_root>/frontend/dist`) exists and contains `index.html`:
  - Serve `index.html` at `GET /` and for client-side SPA paths, plus static files under `dist_dir` (enforcing `resolved_path.is_relative_to(dist_dir.resolve())` against path traversal).
  - Never shadow `/api/*` (unknown `/api/...` routes must still return `404` JSON, not `index.html`) or disabled `/docs`, `/redoc`, `/openapi.json` (`404`).

### 6. Scraper SSRF & Redirect Allowlist (`backend/scraper.py`)
- [x] Define `UnsafeScrapeUrlError(ValueError)` and `validate_scrape_url(url: str, allowed_hosts: Iterable[str] = DEFAULT_ALLOWED_SCRAPE_HOSTS) -> str` enforcing:
  - URL scheme is strictly `"https"`.
  - No embedded credentials (`username` / `password`) in URL.
  - Lowercased `hostname` is non-empty and matches an entry in `allowed_hosts` (default `("lionshorbsulz.de", "www.lionshorbsulz.de")`).
- [x] Validate every outbound URL **before** calling `session.get(...)` and validate every HTTP `3xx` redirect `Location` target (resolving relative URLs via `urljoin`, max 5 hops, without ever sending a request to a disallowed redirect target). Preserve compatibility with custom fake `session` test doubles in `tests/test_scraper.py` that only accept `session.get(url, timeout=...)`.
- [x] Filter out non-allowlisted `<a href>` links in `extract_url` if encountered in HTML, propagate `UnsafeScrapeUrlError` when an initial scrape URL or redirect target is disallowed, and translate `UnsafeScrapeUrlError` at the FastAPI layer into `502 Bad Gateway` without leaking stack traces.
- [x] Thread `allowed_hosts=settings.allowed_scrape_hosts` from `backend/main.py` and `scrape_all_days` into `get_urls` and `scrape_day`.

## Focused Test Scenarios (5–8 Key Rules)
1. **TTL caching prevents redundant upstream scraping:** Repeated calls to `/api/calendar`, `/api/check/day/{day}`, and `/api/check/all` within `CACHE_TTL_SECONDS` return cached payloads while invoking the underlying scraper once per key, and re-scrape after TTL expiry or `clear_scrape_cache()`.
2. **Per-IP sliding-window rate limiting & proxy header trust:** `/api/*` calls (excluding `/api/health`) exceeding `RATE_LIMIT_PER_MINUTE` return `429` with `Retry-After`, and spoofed `CF-Connecting-IP` / `X-Forwarded-For` headers are ignored unless `TRUST_PROXY_HEADERS=true`.
3. **Optional `APP_PASSWORD` HTTP Basic Auth & public `/api/health`:** Empty `APP_PASSWORD` allows open access; non-empty `APP_PASSWORD` enforces `401` + `WWW-Authenticate: Basic` on `/api/*` and `/`, accepts valid credentials (enforcing `APP_USERNAME` when set), omits `APP_PASSWORD` from `/api/config`, and keeps `GET /api/health` unauthenticated (`200`).
4. **Security headers & strict `ALLOWED_ORIGINS` CORS:** Responses carry `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, and `X-Robots-Tag`, and CORS headers are only emitted for configured `ALLOWED_ORIGINS`.
5. **Scraper SSRF scheme & hostname allowlist:** `validate_scrape_url` and scraper fetch functions reject `http://` URLs, URLs with userinfo, and hostnames outside `ALLOWED_SCRAPE_HOSTS` by raising `UnsafeScrapeUrlError` (`ValueError`) before any network request is made.
6. **Scraper redirect allowlist enforcement:** A `3xx` redirect pointing to a disallowed host or `http://` internal address (e.g., `http://127.0.0.1` or `http://169.254.169.254`) raises `UnsafeScrapeUrlError` before following the redirect.
7. **SPA static serving & OpenAPI docs toggle:** `create_app` returns `404` for `/docs`, `/redoc`, and `/openapi.json` unless `ENABLE_DOCS=true`, and when given a `dist_dir` containing `index.html` + assets, serves `/` and static files while blocking path traversal and keeping unknown `/api/*` routes as `404` JSON.

## Definition of Done & Affected Files
- **Affected files:**
  - `backend/config.py`
  - `backend/main.py`
  - `backend/scraper.py`
  - `tests/test_security.py` (7 Red-phase security/hardening tests; all existing tests in `tests/test_api.py` and `tests/test_scraper.py` must continue to pass)
- All new and existing pytest suites pass with zero regressions.

## Resolution Notes
- Extended `Settings` and `load_settings` in `backend/config.py` with `app_password`, `app_username`, `cache_ttl_seconds`, `rate_limit_per_minute`, `trust_proxy_headers`, `allowed_origins`, `allowed_scrape_hosts`, and `enable_docs` while preserving existing field ordering and `/api/config` response shape.
- Implemented `UnsafeScrapeUrlError`, `validate_scrape_url`, `_safe_get` (HTTPS + hostname allowlist + max 5 hops redirect validation compatible with fake `session.get(url, timeout=...)` test doubles), `<a href>` filtering in `extract_url`, and `allowed_hosts` threading in `backend/scraper.py`.
- Implemented `create_app`, optional HTTP Basic Auth, per-IP sliding-window rate limiting (`reset_rate_limiter`), stampede-protected TTL caching (`clear_scrape_cache`), security headers, strict CORS, OpenAPI docs toggle, `502` handling for `UnsafeScrapeUrlError`, and path-traversal-safe SPA static serving in `backend/main.py`.
- Logged cache-keying lesson for monkeypatched `requests.Session.get` tests in `learnings/2026-11-29-in-memory-cache-monkeypatch-keying.md`.
- Verified all 18 tests pass (`tests/test_api.py`, `tests/test_scraper.py`, `tests/test_security.py`).
