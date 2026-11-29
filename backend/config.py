from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

DEFAULT_BASE_TAG_URL = "https://lionshorbsulz.de/tag/adventskalender/"
DEFAULT_STOP_URL = "https://lionshorbsulz.de/2026/12/01/die-ersten-gewinnzahlen-2026/"


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment / .env."""

    ticket_numbers: list[int]
    advent_year: int
    base_tag_url: str
    stop_url: str
    max_pages: int
    request_timeout: float


def _parse_ticket_numbers(raw: str) -> list[int]:
    numbers: list[int] = []
    for part in raw.split(","):
        cleaned = part.strip()
        if not cleaned:
            continue
        numbers.append(int(cleaned))
    return numbers


def load_settings(env_file: str | Path | None = ".env") -> Settings:
    """Load configuration from optional .env file and environment variables."""
    if env_file is not None:
        env_path = Path(env_file)
        if env_path.exists():
            load_dotenv(env_path, override=False)

    raw_tickets = os.getenv("TICKET_NUMBERS", "")
    return Settings(
        ticket_numbers=_parse_ticket_numbers(raw_tickets),
        advent_year=int(os.getenv("ADVENT_YEAR", "2026")),
        base_tag_url=os.getenv("BASE_TAG_URL", DEFAULT_BASE_TAG_URL).strip(),
        stop_url=os.getenv("STOP_URL", DEFAULT_STOP_URL).strip(),
        max_pages=int(os.getenv("MAX_PAGES", "10")),
        request_timeout=float(os.getenv("REQUEST_TIMEOUT", "10")),
    )
