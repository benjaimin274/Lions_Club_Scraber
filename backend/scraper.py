from datetime import datetime
from io import StringIO
import re
from typing import Any

from bs4 import BeautifulSoup
import pandas as pd
import requests

from backend.config import Settings

EXPECTED_COL_NAMES = ["Sponsor", "Gewinn", "Gewinnzahl"]
DATE_URL_RE = re.compile(
    r"/(?P<year>\d{4})/(?P<month>\d{2})/(?P<day>\d{2})/(?P<slug>[^/]+)/?"
)
DATE_TOKEN_RE = re.compile(r"\b\d{1,2}\.\d{1,2}\.\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b")
DEFAULT_HEADERS = {
    "User-Agent": "LionsClubAdventskalenderChecker/1.0 (+https://lionshorbsulz.de)"
}


def _create_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(DEFAULT_HEADERS)
    return session


def extract_url(
    urls: list[str],
    url: str,
    session: requests.Session | None = None,
    timeout: float = 10,
) -> int:
    """Fetch a tag archive page and append post URLs found in entry headers."""
    own_session = session is None
    active_session = session or _create_session()
    try:
        response = active_session.get(url, timeout=timeout)
        if response.status_code >= 400:
            return response.status_code
        soup = BeautifulSoup(response.text, "html.parser")
        for header in soup.find_all("header", class_="entry-header"):
            anchor = header.find("a")
            if anchor and anchor.get("href"):
                urls.append(anchor["href"])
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


def get_urls(
    base_tag_url: str,
    stop_url: str,
    max_pages: int = 10,
    timeout: float = 10,
    session: requests.Session | None = None,
) -> list[str]:
    """Collect post URLs across paginated tag pages within max_pages bounds."""
    if max_pages < 1:
        return []

    own_session = session is None
    active_session = session or _create_session()
    urls: list[str] = []
    base = base_tag_url.rstrip("/")

    try:
        for page_num in range(1, max_pages + 1):
            page_url = f"{base}/" if page_num == 1 else f"{base}/page/{page_num}/"
            before_count = len(urls)
            try:
                status = extract_url(urls, page_url, session=active_session, timeout=timeout)
            except requests.RequestException:
                break

            if status >= 400 or len(urls) == before_count:
                break
            if stop_url and stop_url in urls:
                break
        return filter_urls(urls, stop_url) if stop_url else urls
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
    """Extract Advent day (1..24) from a post URL, or None if out of range."""
    match = _parse_url_parts(url)
    if not match:
        return None
    day = int(match.group("day"))
    if 1 <= day <= 24:
        return day
    return None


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
) -> pd.DataFrame | None:
    """Fetch a post URL and extract its winning-numbers table."""
    own_session = session is None
    active_session = session or _create_session()
    try:
        response = active_session.get(url, timeout=timeout)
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
) -> list[dict[str, Any]]:
    """Scan article prose for standalone ticket numbers, excluding dates and prices."""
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
    return matches


def scrape_day(
    url: str,
    ticket_numbers: list[int],
    session: requests.Session | None = None,
    timeout: float = 10,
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
        response = active_session.get(url, timeout=timeout)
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

    text_matches = parse_post_text_fallback(html, ticket_numbers)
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
        )
        year_prefix = f"/{settings.advent_year}/"
        relevant_urls = [u for u in urls if year_prefix in u]

        days: list[dict[str, Any]] = []
        all_wins: list[dict[str, Any]] = []
        needs_review: list[dict[str, Any]] = []

        for url in relevant_urls:
            day_result = scrape_day(
                url,
                ticket_numbers=settings.ticket_numbers,
                session=active_session,
                timeout=settings.request_timeout,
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
