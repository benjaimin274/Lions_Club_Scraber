import base64
import binascii
from collections import deque
from collections.abc import Callable
import copy
from datetime import datetime
import inspect
import math
from pathlib import Path
import secrets
import threading
import time
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Path as ApiPath, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
import requests

from backend.config import Settings, load_settings
from backend.scraper import (
    UnsafeScrapeUrlError,
    collect_advent_day_candidates,
    get_date,
    get_urls,
    scrape_all_days,
    scrape_day,
    scrape_day_candidates,
    title_of_article,
)

DEFAULT_DIST_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"
RATE_LIMIT_WINDOW_SECONDS = 60.0
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "X-Robots-Tag": "noindex, nofollow",
}

_cache_lock = threading.Lock()
_cache_key_locks: dict[tuple[Any, ...], threading.Lock] = {}
_scrape_cache: dict[tuple[Any, ...], tuple[float, Any]] = {}

_rate_limit_lock = threading.Lock()
_rate_limit_buckets: dict[str, deque[float]] = {}
_rate_limit_last_sweep = 0.0


def clear_scrape_cache() -> None:
    """Clear all cached scrape payloads."""
    with _cache_lock:
        _scrape_cache.clear()
        for key in [k for k, lk in _cache_key_locks.items() if not lk.locked()]:
            _cache_key_locks.pop(key, None)


def reset_rate_limiter() -> None:
    """Reset all per-IP rate limiting buckets."""
    global _rate_limit_last_sweep
    with _rate_limit_lock:
        _rate_limit_buckets.clear()
        _rate_limit_last_sweep = 0.0


def get_settings() -> Settings:
    """Load application settings per request so env overrides take effect."""
    return load_settings()


def _supports_kwarg(fn: Any, kwarg_name: str) -> bool:
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return False
    return any(
        param.kind == inspect.Parameter.VAR_KEYWORD or param.name == kwarg_name
        for param in sig.parameters.values()
    )


def _callable_token(fn: Any) -> Any:
    try:
        hash(fn)
        return fn
    except TypeError:
        return id(fn)


def _settings_cache_key(settings: Settings) -> tuple[Any, ...]:
    return (
        settings.advent_year,
        tuple(settings.ticket_numbers),
        tuple(settings.ticket_number_words),
        settings.base_tag_url,
        settings.stop_url,
        settings.max_pages,
        tuple(settings.allowed_scrape_hosts),
        _callable_token(get_urls),
        _callable_token(scrape_day),
        _callable_token(scrape_all_days),
        _callable_token(requests.Session.get),
    )


def _cached_scrape(
    cache_key: tuple[Any, ...],
    ttl_seconds: int,
    compute_fn: Callable[[], Any],
) -> Any:
    if ttl_seconds <= 0:
        return compute_fn()

    now = time.monotonic()
    with _cache_lock:
        entry = _scrape_cache.get(cache_key)
        if entry is not None:
            expires_at, payload = entry
            if now < expires_at:
                return copy.deepcopy(payload)
            _scrape_cache.pop(cache_key, None)
        key_lock = _cache_key_locks.setdefault(cache_key, threading.Lock())

    with key_lock:
        now = time.monotonic()
        with _cache_lock:
            entry = _scrape_cache.get(cache_key)
            if entry is not None:
                expires_at, payload = entry
                if now < expires_at:
                    return copy.deepcopy(payload)
                _scrape_cache.pop(cache_key, None)

        result = compute_fn()
        stored_at = time.monotonic()
        with _cache_lock:
            expired_keys = [
                k for k, (exp, _) in _scrape_cache.items() if stored_at >= exp
            ]
            for k in expired_keys:
                _scrape_cache.pop(k, None)
            _scrape_cache[cache_key] = (stored_at + ttl_seconds, copy.deepcopy(result))
        return copy.deepcopy(result)


def _resolve_client_ip(request: Request, trust_proxy_headers: bool) -> str:
    if trust_proxy_headers:
        cf_ip = request.headers.get("CF-Connecting-IP", "").strip()
        if cf_ip:
            return cf_ip
        xff = request.headers.get("X-Forwarded-For", "")
        if xff:
            first_ip = xff.split(",")[0].strip()
            if first_ip:
                return first_ip
    return request.client.host if request.client and request.client.host else "unknown"


def _check_rate_limit(client_ip: str, limit: int) -> int | None:
    global _rate_limit_last_sweep
    if limit <= 0:
        return None

    now = time.monotonic()
    cutoff = now - RATE_LIMIT_WINDOW_SECONDS
    with _rate_limit_lock:
        if (
            now - _rate_limit_last_sweep >= RATE_LIMIT_WINDOW_SECONDS
            or now < _rate_limit_last_sweep
        ):
            stale_ips: list[str] = []
            for ip, bucket in _rate_limit_buckets.items():
                while bucket and bucket[0] <= cutoff:
                    bucket.popleft()
                if not bucket:
                    stale_ips.append(ip)
            for ip in stale_ips:
                _rate_limit_buckets.pop(ip, None)
            _rate_limit_last_sweep = now

        bucket = _rate_limit_buckets.get(client_ip)
        if bucket is None:
            bucket = deque()
            _rate_limit_buckets[client_ip] = bucket
        else:
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

        if len(bucket) >= limit:
            return max(1, math.ceil(RATE_LIMIT_WINDOW_SECONDS - (now - bucket[0])))

        bucket.append(now)
        return None


def _unauthorized_response() -> JSONResponse:
    return JSONResponse(
        status_code=401,
        content={"detail": "Unauthorized"},
        headers={"WWW-Authenticate": 'Basic realm="Adventskalender"'},
    )


def _is_basic_auth_valid(request: Request, settings: Settings) -> bool:
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        return False

    scheme, sep, encoded = auth_header.partition(" ")
    if not sep or scheme.lower() != "basic" or not encoded.strip():
        return False

    try:
        raw_bytes = base64.b64decode(encoded.strip(), validate=True)
        decoded = raw_bytes.decode("utf-8")
    except (binascii.Error, ValueError, UnicodeDecodeError):
        return False

    username, colon, password = decoded.partition(":")
    if not colon:
        return False

    password_ok = secrets.compare_digest(
        password.encode("utf-8"),
        settings.app_password.encode("utf-8"),
    )
    username_ok = (
        True
        if settings.app_username == ""
        else secrets.compare_digest(
            username.encode("utf-8"),
            settings.app_username.encode("utf-8"),
        )
    )
    return password_ok and username_ok


def _unavailable_day_result(day: int | None, date_str: str) -> dict[str, Any]:
    return {
        "day": day,
        "date": date_str,
        "title": None,
        "url": None,
        "status": "unavailable",
        "wins": [],
        "text_matches": [],
        "text_fallback": False,
        "needs_review": False,
        "error": None,
    }


def _collect_year_day_candidates(settings: Settings) -> dict[int, list[str]]:
    def _compute() -> dict[int, list[str]]:
        kwargs: dict[str, Any] = {
            "base_tag_url": settings.base_tag_url,
            "stop_url": settings.stop_url,
            "max_pages": settings.max_pages,
            "timeout": settings.request_timeout,
        }
        if _supports_kwarg(get_urls, "allowed_hosts"):
            kwargs["allowed_hosts"] = settings.allowed_scrape_hosts
        if _supports_kwarg(get_urls, "advent_year"):
            kwargs["advent_year"] = settings.advent_year
        urls = get_urls(**kwargs)
        return collect_advent_day_candidates(urls, settings.advent_year)

    cache_key = (
        "year_day_candidates",
        settings.advent_year,
        settings.base_tag_url,
        settings.stop_url,
        settings.max_pages,
        tuple(settings.allowed_scrape_hosts),
        _callable_token(get_urls),
        _callable_token(requests.Session.get),
    )
    return _cached_scrape(cache_key, settings.cache_ttl_seconds, _compute)


def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


def get_config(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    """Return active configuration values without exposing credentials."""
    return {
        "advent_year": settings.advent_year,
        "ticket_numbers": settings.ticket_numbers,
        "base_tag_url": settings.base_tag_url,
        "stop_url": settings.stop_url,
        "max_pages": settings.max_pages,
    }


def get_calendar(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    """Return a 24-day overview of available Advent posts."""

    def _compute() -> dict[str, Any]:
        day_candidates = _collect_year_day_candidates(settings)
        days: list[dict[str, Any]] = []
        for day in range(1, 25):
            candidates = day_candidates.get(day)
            url = candidates[0] if candidates else None
            if url:
                days.append(
                    {
                        "day": day,
                        "date": get_date(url),
                        "title": title_of_article(url),
                        "url": url,
                        "available": True,
                        "status": "available",
                    }
                )
            else:
                days.append(
                    {
                        "day": day,
                        "date": f"{day:02d}.12.{settings.advent_year}",
                        "title": None,
                        "url": None,
                        "available": False,
                        "status": "unavailable",
                    }
                )
        return {"year": settings.advent_year, "days": days}

    cache_key = ("calendar", _settings_cache_key(settings))
    return _cached_scrape(cache_key, settings.cache_ttl_seconds, _compute)


def check_today(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    """Check winning numbers for today's Advent day when within Dec 1-24."""
    today = datetime.now()
    if today.month != 12 or not (1 <= today.day <= 24):
        return _unavailable_day_result(None, today.strftime("%d.%m.%Y"))
    return check_day(day=today.day, settings=settings)


def check_day(
    day: int = ApiPath(..., ge=1, le=24),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Check winning numbers for a specific Advent day (1..24)."""

    def _compute() -> dict[str, Any]:
        day_candidates = _collect_year_day_candidates(settings)
        candidates = day_candidates.get(day)
        if not candidates:
            return _unavailable_day_result(day, f"{day:02d}.12.{settings.advent_year}")
        kwargs: dict[str, Any] = {
            "ticket_numbers": settings.ticket_numbers,
            "timeout": settings.request_timeout,
        }
        if _supports_kwarg(scrape_day, "allowed_hosts"):
            kwargs["allowed_hosts"] = settings.allowed_scrape_hosts
        if _supports_kwarg(scrape_day, "ticket_words"):
            kwargs["ticket_words"] = settings.ticket_number_words
        return scrape_day_candidates(candidates, scrape_fn=scrape_day, **kwargs)

    cache_key = ("check_day", day, _settings_cache_key(settings))
    return _cached_scrape(cache_key, settings.cache_ttl_seconds, _compute)


def check_all(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    """Scrape and aggregate all available Advent days for the configured year."""
    cache_key = ("check_all", _settings_cache_key(settings))
    return _cached_scrape(
        cache_key,
        settings.cache_ttl_seconds,
        lambda: scrape_all_days(settings),
    )


def create_app(
    settings: Settings | None = None,
    dist_dir: Path | None = None,
) -> FastAPI:
    """Create and configure a FastAPI application instance."""
    startup_settings = settings or get_settings()
    docs_url = "/docs" if startup_settings.enable_docs else None
    redoc_url = "/redoc" if startup_settings.enable_docs else None
    openapi_url = "/openapi.json" if startup_settings.enable_docs else None

    fastapi_app = FastAPI(
        title="Lions Club Adventskalender API",
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
    )
    if settings is not None:
        fastapi_app.dependency_overrides[get_settings] = lambda: settings

    @fastapi_app.exception_handler(UnsafeScrapeUrlError)
    def handle_unsafe_scrape_url(
        request: Request,
        exc: UnsafeScrapeUrlError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=502,
            content={"detail": "Upstream scrape URL rejected by security policy."},
        )

    @fastapi_app.middleware("http")
    async def rate_limit_middleware(request: Request, call_next: Callable[..., Any]) -> Any:
        path = request.url.path
        if (path == "/api" or path.startswith("/api/")) and path != "/api/health":
            req_settings = fastapi_app.dependency_overrides.get(get_settings, get_settings)()
            if req_settings.rate_limit_per_minute > 0:
                client_ip = _resolve_client_ip(request, req_settings.trust_proxy_headers)
                retry_after = _check_rate_limit(client_ip, req_settings.rate_limit_per_minute)
                if retry_after is not None:
                    return JSONResponse(
                        status_code=429,
                        content={"detail": "Too many requests. Please try again later."},
                        headers={"Retry-After": str(retry_after)},
                    )
        return await call_next(request)

    @fastapi_app.middleware("http")
    async def basic_auth_middleware(request: Request, call_next: Callable[..., Any]) -> Any:
        is_public_health = request.url.path == "/api/health" and request.method in {"GET", "HEAD"}
        if not is_public_health:
            req_settings = fastapi_app.dependency_overrides.get(get_settings, get_settings)()
            if req_settings.app_password and not _is_basic_auth_valid(request, req_settings):
                return _unauthorized_response()
        return await call_next(request)

    fastapi_app.add_middleware(
        CORSMiddleware,
        allow_origins=startup_settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @fastapi_app.middleware("http")
    async def security_headers_middleware(
        request: Request,
        call_next: Callable[..., Any],
    ) -> Any:
        response = await call_next(request)
        for header_name, header_value in SECURITY_HEADERS.items():
            response.headers[header_name] = header_value
        return response

    fastapi_app.get("/api/health")(health)
    fastapi_app.get("/api/config")(get_config)
    fastapi_app.get("/api/calendar")(get_calendar)
    fastapi_app.get("/api/check/today")(check_today)
    fastapi_app.get("/api/check/day/{day}")(check_day)
    fastapi_app.get("/api/check/all")(check_all)

    resolved_dist = (dist_dir if dist_dir is not None else DEFAULT_DIST_DIR).resolve()
    index_file = resolved_dist / "index.html"
    if resolved_dist.is_dir() and index_file.is_file():
        @fastapi_app.get("/", include_in_schema=False)
        def serve_spa_root() -> FileResponse:
            return FileResponse(index_file)

        @fastapi_app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str) -> FileResponse:
            normalized = full_path.lstrip("/")
            if normalized == "api" or normalized.startswith("api/"):
                raise HTTPException(status_code=404, detail="Not Found")
            if not startup_settings.enable_docs and normalized.split("/")[0] in {
                "docs",
                "redoc",
                "openapi.json",
            }:
                raise HTTPException(status_code=404, detail="Not Found")

            if normalized:
                candidate = (resolved_dist / normalized).resolve()
                if not candidate.is_relative_to(resolved_dist):
                    raise HTTPException(status_code=404, detail="Not Found")
                if candidate.is_file():
                    if candidate.suffix == ".webmanifest":
                        return FileResponse(
                            candidate,
                            media_type="application/manifest+json",
                        )
                    if normalized == "sw.js":
                        return FileResponse(
                            candidate,
                            media_type="application/javascript",
                            headers={"Cache-Control": "no-cache"},
                        )
                    if normalized.startswith("icons/") and candidate.suffix == ".png":
                        return FileResponse(
                            candidate,
                            media_type="image/png",
                        )
                    return FileResponse(candidate)

            return FileResponse(index_file)

    return fastapi_app


app = create_app()
