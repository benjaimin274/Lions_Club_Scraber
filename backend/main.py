from datetime import datetime
from typing import Any

from fastapi import Depends, FastAPI, Path
from fastapi.middleware.cors import CORSMiddleware

from backend.config import Settings, load_settings
from backend.scraper import (
    get_date,
    get_day,
    get_urls,
    scrape_all_days,
    scrape_day,
    title_of_article,
)

app = FastAPI(title="Lions Club Adventskalender API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_settings() -> Settings:
    """Load application settings per request so env overrides take effect."""
    return load_settings()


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


def _collect_year_day_urls(settings: Settings) -> dict[int, str]:
    urls = get_urls(
        base_tag_url=settings.base_tag_url,
        stop_url=settings.stop_url,
        max_pages=settings.max_pages,
        timeout=settings.request_timeout,
    )
    year_prefix = f"/{settings.advent_year}/"
    day_urls: dict[int, str] = {}
    for url in urls:
        if year_prefix not in url:
            continue
        day = get_day(url)
        if day is not None and day not in day_urls:
            day_urls[day] = url
    return day_urls


@app.get("/api/health")
def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/api/config")
def get_config(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    """Return active configuration values."""
    return {
        "advent_year": settings.advent_year,
        "ticket_numbers": settings.ticket_numbers,
        "base_tag_url": settings.base_tag_url,
        "stop_url": settings.stop_url,
        "max_pages": settings.max_pages,
    }


@app.get("/api/calendar")
def get_calendar(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    """Return a 24-day overview of available Advent posts."""
    day_urls = _collect_year_day_urls(settings)
    days: list[dict[str, Any]] = []
    for day in range(1, 25):
        url = day_urls.get(day)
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


@app.get("/api/check/today")
def check_today(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    """Check winning numbers for today's Advent day when within Dec 1-24."""
    today = datetime.now()
    if today.month != 12 or not (1 <= today.day <= 24):
        return _unavailable_day_result(None, today.strftime("%d.%m.%Y"))
    return check_day(day=today.day, settings=settings)


@app.get("/api/check/day/{day}")
def check_day(
    day: int = Path(..., ge=1, le=24),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Check winning numbers for a specific Advent day (1..24)."""
    day_urls = _collect_year_day_urls(settings)
    url = day_urls.get(day)
    if not url:
        return _unavailable_day_result(day, f"{day:02d}.12.{settings.advent_year}")
    return scrape_day(
        url,
        ticket_numbers=settings.ticket_numbers,
        timeout=settings.request_timeout,
    )


@app.get("/api/check/all")
def check_all(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    """Scrape and aggregate all available Advent days for the configured year."""
    return scrape_all_days(settings)
