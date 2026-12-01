from dataclasses import dataclass, field
import os
from pathlib import Path
from dotenv import load_dotenv

DEFAULT_BASE_TAG_URL = "https://lionshorbsulz.de/2026/12/"
DEFAULT_STOP_URL = "https://lionshorbsulz.de/2026/12/01/das-erste-tuerchen-ist-offen-1-dezember-2026/"
DEFAULT_ALLOWED_ORIGINS = ["http://localhost:5173"]
DEFAULT_ALLOWED_SCRAPE_HOSTS = ("lionshorbsulz.de", "www.lionshorbsulz.de")


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment / .env."""

    ticket_numbers: list[int]
    advent_year: int
    base_tag_url: str
    stop_url: str
    max_pages: int
    request_timeout: float
    app_password: str = ""
    app_username: str = ""
    cache_ttl_seconds: int = 600
    rate_limit_per_minute: int = 30
    trust_proxy_headers: bool = False
    allowed_origins: list[str] = field(default_factory=lambda: list(DEFAULT_ALLOWED_ORIGINS))
    allowed_scrape_hosts: tuple[str, ...] = DEFAULT_ALLOWED_SCRAPE_HOSTS
    enable_docs: bool = False
    ticket_number_words: list[str] = field(default_factory=list)


def _parse_ticket_numbers(raw: str) -> list[int]:
    numbers: list[int] = []
    for part in raw.split(","):
        cleaned = part.strip()
        if not cleaned:
            continue
        numbers.append(int(cleaned))
    return numbers


def _parse_ticket_words(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]


def _parse_bool(raw: str | None, default: bool = False) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _parse_origins(raw: str | None) -> list[str]:
    if raw is None:
        return list(DEFAULT_ALLOWED_ORIGINS)
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


def _parse_scrape_hosts(raw: str | None) -> tuple[str, ...]:
    if raw is None:
        return DEFAULT_ALLOWED_SCRAPE_HOSTS
    hosts = tuple(host.strip().lower() for host in raw.split(",") if host.strip())
    return hosts or DEFAULT_ALLOWED_SCRAPE_HOSTS


def load_settings(env_file: str | Path | None = ".env") -> Settings:
    """Load configuration from optional .env file and environment variables."""
    if env_file is not None:
        env_path = Path(env_file)
        if env_path.exists():
            load_dotenv(env_path, override=False)

    raw_tickets = os.getenv("TICKET_NUMBERS", "")
    advent_year = int(os.getenv("ADVENT_YEAR", "2026"))
    default_base_url = f"https://lionshorbsulz.de/{advent_year}/12/"
    raw_base_url = os.getenv("BASE_TAG_URL")
    base_tag_url = raw_base_url.strip() if raw_base_url is not None and raw_base_url.strip() else default_base_url
    return Settings(
        ticket_numbers=_parse_ticket_numbers(raw_tickets),
        advent_year=advent_year,
        base_tag_url=base_tag_url,
        stop_url=os.getenv("STOP_URL", DEFAULT_STOP_URL).strip(),
        max_pages=int(os.getenv("MAX_PAGES", "10")),
        request_timeout=float(os.getenv("REQUEST_TIMEOUT", "10")),
        app_password=os.getenv("APP_PASSWORD", ""),
        app_username=os.getenv("APP_USERNAME", ""),
        cache_ttl_seconds=int(os.getenv("CACHE_TTL_SECONDS", "600")),
        rate_limit_per_minute=int(os.getenv("RATE_LIMIT_PER_MINUTE", "30")),
        trust_proxy_headers=_parse_bool(os.getenv("TRUST_PROXY_HEADERS"), default=False),
        allowed_origins=_parse_origins(os.getenv("ALLOWED_ORIGINS")),
        allowed_scrape_hosts=_parse_scrape_hosts(os.getenv("ALLOWED_SCRAPE_HOSTS")),
        enable_docs=_parse_bool(os.getenv("ENABLE_DOCS"), default=False),
        ticket_number_words=_parse_ticket_words(os.getenv("TICKET_NUMBER_WORDS")),
    )
