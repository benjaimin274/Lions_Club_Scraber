from collections.abc import Callable, Iterable, Sequence
from datetime import datetime
import inspect
from io import StringIO
import re
from typing import Any
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
import pandas as pd
import requests

from backend.config import DEFAULT_ALLOWED_SCRAPE_HOSTS, Settings

EXPECTED_COL_NAMES = ["Sponsor", "Gewinn", "Gewinnzahl"]
ADVENT_SLUG_HINTS = (
    "tuerchen",
    "türchen",
    "gewinnzahl",
    "adventskalender",
    "kalender",
    "dezember",
)
DATE_URL_RE = re.compile(
    r"/(?P<year>\d{4})/(?P<month>\d{2})/(?P<day>\d{2})/(?P<slug>[^/]+)/?"
)
DATE_TOKEN_RE = re.compile(r"\b\d{1,2}\.\d{1,2}\.\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b")
DEFAULT_HEADERS = {
    "User-Agent": "LionsClubAdventskalenderChecker/1.0 (+https://lionshorbsulz.de)"
}


class UnsafeScrapeUrlError(ValueError):
    """Raised when a scrape target or redirect URL violates the SSRF allowlist."""


def validate_scrape_url(
    url: str,
    allowed_hosts: Iterable[str] = DEFAULT_ALLOWED_SCRAPE_HOSTS,
) -> str:
    """Validate that a scrape URL uses HTTPS, has no userinfo, and targets an allowed host."""
    if not isinstance(url, str) or not url.strip():
        raise UnsafeScrapeUrlError("Scrape URL must be a non-empty string.")

    try:
        parsed = urlsplit(url)
        _ = parsed.port
    except ValueError as exc:
        raise UnsafeScrapeUrlError(f"Malformed scrape URL: {url}") from exc

    if parsed.scheme.lower() != "https":
        raise UnsafeScrapeUrlError(f"Disallowed URL scheme for scraping: {parsed.scheme!r}")

    if parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
        raise UnsafeScrapeUrlError("Scrape URL must not contain embedded credentials.")

    allowed_set = {host.strip().lower() for host in allowed_hosts if host and host.strip()}
    hostname = (parsed.hostname or "").lower()
    if not hostname or hostname not in allowed_set:
        raise UnsafeScrapeUrlError(f"Disallowed scrape host: {hostname!r}")

    return url


def _supports_allow_redirects(session_get: Any) -> bool:
    try:
        sig = inspect.signature(session_get)
    except (TypeError, ValueError):
        return False
    return any(
        param.kind == inspect.Parameter.VAR_KEYWORD or param.name == "allow_redirects"
        for param in sig.parameters.values()
    )


def _extract_location_header(response: Any) -> str | None:
    headers = getattr(response, "headers", None) or {}
    for key, value in headers.items():
        if str(key).lower() == "location":
            return str(value)
    return None


def _safe_get(
    session: Any,
    url: str,
    timeout: float,
    allowed_hosts: Iterable[str] = DEFAULT_ALLOWED_SCRAPE_HOSTS,
    max_redirects: int = 5,
) -> Any:
    """Fetch an allowlisted HTTPS URL and validate any HTTP 3xx redirect targets."""
    current_url = validate_scrape_url(url, allowed_hosts=allowed_hosts)
    use_allow_redirects = _supports_allow_redirects(session.get)

    for hop in range(max_redirects + 1):
        if use_allow_redirects:
            response = session.get(current_url, timeout=timeout, allow_redirects=False)
        else:
            response = session.get(current_url, timeout=timeout)

        if 300 <= response.status_code < 400:
            location = _extract_location_header(response)
            if not location:
                return response
            next_url = urljoin(current_url, location)
            current_url = validate_scrape_url(next_url, allowed_hosts=allowed_hosts)
            if hop >= max_redirects:
                raise requests.TooManyRedirects(f"Exceeded {max_redirects} redirects")
            continue

        return response

    raise requests.TooManyRedirects(f"Exceeded {max_redirects} redirects")


def _create_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(DEFAULT_HEADERS)
    return session


def extract_url(
    urls: list[str],
    url: str,
    session: requests.Session | None = None,
    timeout: float = 10,
    allowed_hosts: Iterable[str] = DEFAULT_ALLOWED_SCRAPE_HOSTS,
) -> int:
    """Fetch a tag archive page and append allowlisted post URLs found in entry headers."""
    own_session = session is None
    active_session = session or _create_session()
    try:
        response = _safe_get(
            active_session,
            url,
            timeout=timeout,
            allowed_hosts=allowed_hosts,
        )
        if response.status_code >= 400:
            return response.status_code
        soup = BeautifulSoup(response.text, "html.parser")
        for header in soup.find_all("header", class_="entry-header"):
            anchor = header.find("a")
            if anchor and anchor.get("href"):
                candidate = urljoin(url, anchor["href"])
                try:
                    valid_url = validate_scrape_url(candidate, allowed_hosts=allowed_hosts)
                except UnsafeScrapeUrlError:
                    continue
                urls.append(valid_url)
        return response.status_code
    finally:
        if own_session:
            active_session.close()


def filter_urls(urls: list[str], stop_url: str) -> list[str]:
    """Slice urls up to and including stop_url when present."""
    if stop_url in urls:
        stop_index = urls.index(stop_url) + 1
        return urls[:stop_index]
    return list(urls)


def _build_source_urls(base_tag_url: str, advent_year: int | None) -> list[str]:
    """Build deduplicated archive URLs, adding the December archive for advent_year."""
    sources = [base_tag_url]
    if advent_year is None:
        return sources

    try:
        parsed = urlsplit(base_tag_url)
    except ValueError:
        return sources

    if parsed.scheme and parsed.netloc:
        december_url = f"{parsed.scheme}://{parsed.netloc}/{advent_year}/12/"
        if december_url.rstrip("/") != base_tag_url.rstrip("/"):
            sources.append(december_url)
    return sources


def _paginate_archive_urls(
    archive_url: str,
    stop_url: str,
    max_pages: int,
    timeout: float,
    session: requests.Session,
    allowed_hosts: Iterable[str],
) -> list[str]:
    """Collect post URLs from a single paginated WordPress archive."""
    urls: list[str] = []
    base = archive_url.rstrip("/")

    for page_num in range(1, max_pages + 1):
        page_url = f"{base}/" if page_num == 1 else f"{base}/page/{page_num}/"
        before_count = len(urls)
        try:
            status = extract_url(
                urls,
                page_url,
                session=session,
                timeout=timeout,
                allowed_hosts=allowed_hosts,
            )
        except requests.RequestException:
            break

        if status >= 400 or len(urls) == before_count:
            break
        if stop_url and stop_url in urls:
            break
    return filter_urls(urls, stop_url) if stop_url else urls


def get_urls(
    base_tag_url: str,
    stop_url: str,
    max_pages: int = 10,
    timeout: float = 10,
    session: requests.Session | None = None,
    allowed_hosts: Iterable[str] = DEFAULT_ALLOWED_SCRAPE_HOSTS,
    advent_year: int | None = None,
) -> list[str]:
    """Collect post URLs across configured archive pages within max_pages bounds."""
    if max_pages < 1:
        return []

    own_session = session is None
    active_session = session or _create_session()
    source_urls = _build_source_urls(base_tag_url, advent_year)
    collected: list[str] = []

    try:
        if len(source_urls) == 1:
            return _paginate_archive_urls(
                archive_url=source_urls[0],
                stop_url=stop_url,
                max_pages=max_pages,
                timeout=timeout,
                session=active_session,
                allowed_hosts=allowed_hosts,
            )
        for source_url in source_urls:
            collected.extend(
                _paginate_archive_urls(
                    archive_url=source_url,
                    stop_url=stop_url,
                    max_pages=max_pages,
                    timeout=timeout,
                    session=active_session,
                    allowed_hosts=allowed_hosts,
                )
            )
        return list(dict.fromkeys(collected))
    finally:
        if own_session:
            active_session.close()


def _parse_url_parts(url: str) -> re.Match[str] | None:
    return DATE_URL_RE.search(url)


def get_date(url: str) -> str | None:
    """Extract DD.MM.YYYY date string from a post URL."""
    match = _parse_url_parts(url)
    if not match:
        return None
    raw_date = f"{match.group('year')}/{match.group('month')}/{match.group('day')}"
    try:
        return datetime.strptime(raw_date, "%Y/%m/%d").strftime("%d.%m.%Y")
    except ValueError:
        return None


def get_day(url: str) -> int | None:
    """Extract Advent day (1..24) from a December post URL, or None if out of range."""
    match = _parse_url_parts(url)
    if not match:
        return None
    if int(match.group("month")) != 12:
        return None
    day = int(match.group("day"))
    if 1 <= day <= 24:
        return day
    return None


def _has_advent_slug_hint(url: str) -> bool:
    slug = (title_of_article(url) or "").lower()
    return any(hint in slug for hint in ADVENT_SLUG_HINTS)


def collect_advent_day_candidates(
    urls: Iterable[str],
    advent_year: int,
) -> dict[int, list[str]]:
    """Map Advent day (1..24) to ordered candidate post URLs for advent_year."""
    day_candidates: dict[int, list[str]] = {}
    for url in urls:
        match = _parse_url_parts(url)
        if not match:
            continue
        if int(match.group("year")) != advent_year or int(match.group("month")) != 12:
            continue
        day = int(match.group("day"))
        if 1 <= day <= 24:
            bucket = day_candidates.setdefault(day, [])
            if url not in bucket:
                bucket.append(url)

    for day, bucket in day_candidates.items():
        if len(bucket) > 1:
            day_candidates[day] = sorted(
                bucket,
                key=lambda candidate: 0 if _has_advent_slug_hint(candidate) else 1,
            )
    return day_candidates


def collect_advent_day_urls(urls: Iterable[str], advent_year: int) -> dict[int, str]:
    """Map Advent day (1..24) to the highest-priority matching December post URL."""
    return {
        day: candidates[0]
        for day, candidates in collect_advent_day_candidates(urls, advent_year).items()
    }


def title_of_article(url: str) -> str | None:
    """Extract the article slug from a post URL."""
    match = _parse_url_parts(url)
    if not match:
        return None
    return match.group("slug")


def get_table_from_html(html: str) -> pd.DataFrame | None:
    """Parse the first WordPress fixed-layout table from HTML, if present."""
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", class_="has-fixed-layout")
    if table is None:
        return None
    tables = pd.read_html(StringIO(str(table)))
    return tables[0] if tables else None


def get_table(
    url: str,
    session: requests.Session | None = None,
    timeout: float = 10,
    allowed_hosts: Iterable[str] = DEFAULT_ALLOWED_SCRAPE_HOSTS,
) -> pd.DataFrame | None:
    """Fetch a post URL and extract its winning-numbers table."""
    own_session = session is None
    active_session = session or _create_session()
    try:
        response = _safe_get(
            active_session,
            url,
            timeout=timeout,
            allowed_hosts=allowed_hosts,
        )
        if response.status_code >= 400:
            return None
        return get_table_from_html(response.text)
    except requests.RequestException:
        return None
    finally:
        if own_session:
            active_session.close()


def fix_table(df: pd.DataFrame | None) -> pd.DataFrame | None:
    """Normalize a 3-column winning-numbers DataFrame (headerless or with header)."""
    if df is None or df.empty or df.shape[1] != 3:
        return None

    cleaned = df.copy()
    first_row = [str(cell).strip() for cell in cleaned.iloc[0, :].tolist()]
    if first_row == EXPECTED_COL_NAMES:
        cleaned = cleaned.drop(cleaned.index[0]).reset_index(drop=True)

    cleaned.columns = EXPECTED_COL_NAMES
    cleaned["Gewinnzahl"] = pd.to_numeric(cleaned["Gewinnzahl"], errors="coerce")
    return cleaned


def gather_winning_numbers(
    url: str,
    df: pd.DataFrame,
    ticket_numbers: list[int],
) -> list[dict[str, Any]]:
    """Return matching win records for configured ticket_numbers."""
    target_set = set(ticket_numbers)
    german_date = get_date(url)
    wins: list[dict[str, Any]] = []

    for _, row in df.iterrows():
        raw_num = row["Gewinnzahl"]
        if pd.isna(raw_num):
            continue
        try:
            num = int(raw_num)
        except (TypeError, ValueError):
            continue

        if num in target_set:
            wins.append(
                {
                    "Datum": german_date,
                    "Sponsor": str(row["Sponsor"]),
                    "Gewinn": str(row["Gewinn"]),
                    "Gewinnzahl": num,
                }
            )
    return wins


def _overlaps_date(text: str, start: int, end: int) -> bool:
    for date_match in DATE_TOKEN_RE.finditer(text):
        if start >= date_match.start() and end <= date_match.end():
            return True
    return False


def _has_currency_context(text: str, start: int, end: int) -> bool:
    after = text[end : end + 12]
    before = text[max(0, start - 12) : start]
    if re.match(r"^\s*(?:€|EUR\b|Euro\b)", after, flags=re.IGNORECASE):
        return True
    if re.search(r"(?:€|EUR|Euro)\s*$", before, flags=re.IGNORECASE):
        return True
    return False


def parse_post_text_fallback(
    html: str,
    ticket_numbers: list[int],
    excerpt_radius: int = 45,
    ticket_words: Iterable[str] = (),
) -> list[dict[str, Any]]:
    """Scan article prose for standalone ticket numbers or configured written-out words."""
    soup = BeautifulSoup(html, "html.parser")
    container = (
        soup.find("div", class_="entry-content")
        or soup.find("article")
        or soup.body
        or soup
    )
    text = " ".join(container.get_text(" ", strip=True).split())
    if not text:
        return []

    matches: list[dict[str, Any]] = []
    seen_tickets: set[int] = set()
    seen_words: set[str] = set()

    for ticket in ticket_numbers:
        pattern = re.compile(rf"\b{re.escape(str(ticket))}\b")
        for hit in pattern.finditer(text):
            if _overlaps_date(text, hit.start(), hit.end()):
                continue
            if _has_currency_context(text, hit.start(), hit.end()):
                continue
            if ticket in seen_tickets:
                continue
            seen_tickets.add(ticket)
            left = max(0, hit.start() - excerpt_radius)
            right = min(len(text), hit.end() + excerpt_radius)
            matches.append(
                {
                    "ticket_number": ticket,
                    "excerpt": text[left:right].strip(),
                }
            )

    for raw_word in ticket_words:
        word = raw_word.strip()
        if not word:
            continue
        word_key = word.lower()
        if word_key in seen_words:
            continue
        pattern = re.compile(rf"\b{re.escape(word)}\b", flags=re.IGNORECASE)
        hit = pattern.search(text)
        if hit is None:
            continue
        seen_words.add(word_key)
        left = max(0, hit.start() - excerpt_radius)
        right = min(len(text), hit.end() + excerpt_radius)
        matches.append(
            {
                "ticket_number": word,
                "excerpt": text[left:right].strip(),
            }
        )

    return matches


def scrape_day(
    url: str,
    ticket_numbers: list[int],
    session: requests.Session | None = None,
    timeout: float = 10,
    allowed_hosts: Iterable[str] = DEFAULT_ALLOWED_SCRAPE_HOSTS,
    ticket_words: Iterable[str] = (),
) -> dict[str, Any]:
    """Scrape a single post URL and return a structured per-day result."""
    base_result: dict[str, Any] = {
        "day": get_day(url),
        "date": get_date(url),
        "title": title_of_article(url),
        "url": url,
        "status": "unavailable",
        "wins": [],
        "text_matches": [],
        "text_fallback": False,
        "needs_review": False,
        "error": None,
    }

    own_session = session is None
    active_session = session or _create_session()
    try:
        response = _safe_get(
            active_session,
            url,
            timeout=timeout,
            allowed_hosts=allowed_hosts,
        )
        if response.status_code >= 400:
            base_result["error"] = f"HTTP {response.status_code}"
            return base_result
        html = response.text
    except requests.RequestException as exc:
        base_result["error"] = str(exc)
        return base_result
    finally:
        if own_session:
            active_session.close()

    df = fix_table(get_table_from_html(html))
    if df is not None:
        wins = gather_winning_numbers(url, df, ticket_numbers)
        base_result["wins"] = wins
        base_result["status"] = "won" if wins else "no_win"
        return base_result

    text_matches = parse_post_text_fallback(
        html, ticket_numbers, ticket_words=ticket_words
    )
    if text_matches:
        base_result["status"] = "text_match"
        base_result["text_matches"] = text_matches
        base_result["text_fallback"] = True
        base_result["needs_review"] = True
        return base_result

    base_result["status"] = "error"
    base_result["needs_review"] = True
    base_result["error"] = "No valid table found"
    return base_result


_RESULT_PRIORITY = {
    "won": 0,
    "no_win": 0,
    "text_match": 1,
    "error": 2,
    "unavailable": 3,
}


def scrape_day_candidates(
    urls: Sequence[str],
    *,
    scrape_fn: Callable[..., dict[str, Any]] = scrape_day,
    **scrape_kwargs: Any,
) -> dict[str, Any]:
    """Scrape candidate URLs for a single Advent day, preferring valid table results."""
    best_result: dict[str, Any] | None = None
    best_rank = 99

    for url in urls:
        result = scrape_fn(url, **scrape_kwargs)
        rank = _RESULT_PRIORITY.get(result.get("status", "error"), 2)
        if rank == 0:
            return result
        if rank < best_rank:
            best_result = result
            best_rank = rank

    assert best_result is not None
    return best_result


def scrape_all_days(
    settings: Settings,
    session: requests.Session | None = None,
) -> dict[str, Any]:
    """Scrape all configured Advent posts and return aggregated structured results."""
    own_session = session is None
    active_session = session or _create_session()
    try:
        urls = get_urls(
            base_tag_url=settings.base_tag_url,
            stop_url=settings.stop_url,
            max_pages=settings.max_pages,
            timeout=settings.request_timeout,
            session=active_session,
            allowed_hosts=settings.allowed_scrape_hosts,
            advent_year=settings.advent_year,
        )
        day_candidates = collect_advent_day_candidates(urls, settings.advent_year)

        days: list[dict[str, Any]] = []
        all_wins: list[dict[str, Any]] = []
        needs_review: list[dict[str, Any]] = []

        for candidates in day_candidates.values():
            day_result = scrape_day_candidates(
                candidates,
                ticket_numbers=settings.ticket_numbers,
                session=active_session,
                timeout=settings.request_timeout,
                allowed_hosts=settings.allowed_scrape_hosts,
                ticket_words=settings.ticket_number_words,
            )
            days.append(day_result)
            all_wins.extend(day_result["wins"])
            if day_result["needs_review"]:
                needs_review.append(day_result)

        return {
            "year": settings.advent_year,
            "days": days,
            "wins": all_wins,
            "needs_review": needs_review,
        }
    finally:
        if own_session:
            active_session.close()
