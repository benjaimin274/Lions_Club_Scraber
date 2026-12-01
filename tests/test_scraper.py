import pandas as pd
import pytest
from unittest.mock import MagicMock

from backend.config import load_settings
from backend.scraper import (
    extract_url,
    fix_table,
    gather_winning_numbers,
    get_date,
    get_day,
    get_urls,
    parse_post_text_fallback,
    scrape_day,
    title_of_article,
)


def _mock_response(status_code: int = 200, text: str = "") -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.text = text
    resp.raise_for_status = MagicMock()
    if status_code >= 400:
        import requests

        resp.raise_for_status.side_effect = requests.HTTPError(f"{status_code} Error")
    return resp


def test_config_loads_comma_separated_ticket_numbers(monkeypatch):
    monkeypatch.setenv("TICKET_NUMBERS", "0630, 0615, 1157")
    monkeypatch.setenv("ADVENT_YEAR", "2026")
    monkeypatch.setenv("BASE_TAG_URL", "https://lionshorbsulz.de/tag/adventskalender/")
    monkeypatch.setenv("STOP_URL", "https://lionshorbsulz.de/2026/12/01/start/")
    monkeypatch.setenv("MAX_PAGES", "5")
    monkeypatch.setenv("REQUEST_TIMEOUT", "12")

    settings = load_settings(env_file=None)

    assert settings.ticket_numbers == [630, 615, 1157]
    assert settings.advent_year == 2026
    assert settings.base_tag_url == "https://lionshorbsulz.de/tag/adventskalender/"
    assert settings.stop_url == "https://lionshorbsulz.de/2026/12/01/start/"
    assert settings.max_pages == 5
    assert settings.request_timeout == 12


def test_config_defaults_to_year_december_archive(monkeypatch):
    monkeypatch.delenv("BASE_TAG_URL", raising=False)
    monkeypatch.setenv("ADVENT_YEAR", "2027")
    monkeypatch.setenv("TICKET_NUMBERS", "230")

    settings = load_settings(env_file=None)
    assert settings.advent_year == 2027
    assert settings.base_tag_url == "https://lionshorbsulz.de/2027/12/"


def test_extract_url_and_bounded_pagination(monkeypatch):
    page1_html = """
    <html><body>
      <header class="entry-header"><a href="https://lionshorbsulz.de/2026/12/03/day-3/">Day 3</a></header>
      <header class="entry-header"><a href="https://lionshorbsulz.de/2026/12/02/day-2/">Day 2</a></header>
    </body></html>
    """
    page2_html = """
    <html><body>
      <header class="entry-header"><a href="https://lionshorbsulz.de/2026/12/01/day-1/">Day 1</a></header>
      <header class="entry-header"><a href="https://lionshorbsulz.de/2025/12/24/old/">Old</a></header>
    </body></html>
    """

    # Case 1: stops at STOP_URL
    session = MagicMock()
    session.get.side_effect = [
        _mock_response(200, page1_html),
        _mock_response(200, page2_html),
    ]
    urls = get_urls(
        base_tag_url="https://lionshorbsulz.de/tag/adventskalender/",
        stop_url="https://lionshorbsulz.de/2026/12/01/day-1/",
        max_pages=5,
        timeout=5,
        session=session,
    )
    assert urls == [
        "https://lionshorbsulz.de/2026/12/03/day-3/",
        "https://lionshorbsulz.de/2026/12/02/day-2/",
        "https://lionshorbsulz.de/2026/12/01/day-1/",
    ]

    # Case 2: stops on 404 without crashing
    session_404 = MagicMock()
    session_404.get.side_effect = [
        _mock_response(200, page1_html),
        _mock_response(404, "Not Found"),
    ]
    urls_404 = get_urls(
        base_tag_url="https://lionshorbsulz.de/tag/adventskalender/",
        stop_url="https://lionshorbsulz.de/2026/12/01/never-found/",
        max_pages=5,
        timeout=5,
        session=session_404,
    )
    assert urls_404 == [
        "https://lionshorbsulz.de/2026/12/03/day-3/",
        "https://lionshorbsulz.de/2026/12/02/day-2/",
    ]

    # Case 3: stops at MAX_PAGES
    session_max = MagicMock()
    session_max.get.return_value = _mock_response(200, page1_html)
    urls_max = get_urls(
        base_tag_url="https://lionshorbsulz.de/tag/adventskalender/",
        stop_url="https://lionshorbsulz.de/2026/12/01/never-found/",
        max_pages=2,
        timeout=5,
        session=session_max,
    )
    assert session_max.get.call_count == 2
    assert len(urls_max) == 4


def test_regex_parses_date_day_and_title_from_url():
    url = "https://lionshorbsulz.de/2025/12/08/gewinnzahlen-fuer-den-8-dezember-2025/"
    assert get_date(url) == "08.12.2025"
    assert get_day(url) == 8
    assert title_of_article(url) == "gewinnzahlen-fuer-den-8-dezember-2025"

    # Out of Advent range (day 25) should return None for day
    url_25 = "https://lionshorbsulz.de/2025/12/25/weihnachten/"
    assert get_date(url_25) == "25.12.2025"
    assert get_day(url_25) is None

    # Non-December posts must never be treated as Advent days
    for non_dec_url, expected_date in [
        ("https://lionshorbsulz.de/2026/11/05/hier-gibt-es-unseren-lions-adventskalender/", "05.11.2026"),
        ("https://lionshorbsulz.de/2026/02/02/gewinnerin-kommt-aus-bieringen/", "02.02.2026"),
    ]:
        assert get_date(non_dec_url) == expected_date
        assert get_day(non_dec_url) is None


def test_fix_table_handles_headers_columns_and_non_numeric():
    # With header row
    df_with_header = pd.DataFrame([
        ["Sponsor", "Gewinn", "Gewinnzahl"],
        ["Bäckerei", "20 €", "692"],
        ["Optik", "50 €", "abc"],
    ])
    fixed = fix_table(df_with_header)
    assert list(fixed.columns) == ["Sponsor", "Gewinn", "Gewinnzahl"]
    assert len(fixed) == 2
    assert fixed.loc[0, "Gewinnzahl"] == 692
    assert pd.isna(fixed.loc[1, "Gewinnzahl"])

    # Without header row
    df_no_header = pd.DataFrame([
        ["Friseur", "25 €", "795"],
    ])
    fixed_no_header = fix_table(df_no_header)
    assert list(fixed_no_header.columns) == ["Sponsor", "Gewinn", "Gewinnzahl"]
    assert len(fixed_no_header) == 1
    assert fixed_no_header.loc[0, "Gewinnzahl"] == 795

    # Wrong column count -> None
    df_wrong_cols = pd.DataFrame([["Only", "Two"]])
    assert fix_table(df_wrong_cols) is None
    assert fix_table(None) is None


def test_gather_winning_numbers_matches_only_configured_tickets():
    url = "https://lionshorbsulz.de/2026/12/08/gewinnzahlen-fuer-den-8-dezember-2026/"
    df = pd.DataFrame({
        "Sponsor": ["A", "B", "C", "D"],
        "Gewinn": ["10 €", "20 €", "30 €", "40 €"],
        "Gewinnzahl": [513, 692, 795, 799],
    })
    wins = gather_winning_numbers(url, df, ticket_numbers=[692, 795])
    assert len(wins) == 2
    assert [w["Gewinnzahl"] for w in wins] == [692, 795]
    assert all(w["Datum"] == "08.12.2026" for w in wins)


def test_text_fallback_extractor_and_empty_results():
    # Prose post with standalone ticket number, plus date and price distractors
    prose_html = """
    <html><body>
      <article>
        <div class="entry-content">
          <p>Am 06.12.2025 gab es Preise im Wert von 692 € und 795 Euro.</p>
          <p>Die heutige Gewinnzahl lautet 799 für einen Gutschein über 50 €.</p>
        </div>
      </article>
    </body></html>
    """
    matches = parse_post_text_fallback(prose_html, ticket_numbers=[692, 795, 799])
    assert len(matches) == 1
    assert matches[0]["ticket_number"] == 799
    assert "799" in matches[0]["excerpt"]

    # scrape_day with prose match -> status="text_match", text_fallback=True, needs_review=True
    session_match = MagicMock()
    session_match.get.return_value = _mock_response(200, prose_html)
    result_match = scrape_day(
        "https://lionshorbsulz.de/2026/12/06/nikolaus-2026/",
        ticket_numbers=[692, 795, 799],
        session=session_match,
    )
    assert result_match["status"] == "text_match"
    assert result_match["text_fallback"] is True
    assert result_match["needs_review"] is True
    assert result_match["url"] == "https://lionshorbsulz.de/2026/12/06/nikolaus-2026/"

    # scrape_day with no table and no ticket match -> status="error", needs_review=True
    empty_prose_html = """
    <html><body>
      <article><div class="entry-content"><p>Frohen Nikolaus!</p></div></article>
    </body></html>
    """
    session_empty = MagicMock()
    session_empty.get.return_value = _mock_response(200, empty_prose_html)
    result_empty = scrape_day(
        "https://lionshorbsulz.de/2026/12/06/nikolaus-2026/",
        ticket_numbers=[692, 795, 799],
        session=session_empty,
    )
    assert result_empty["status"] == "error"
    assert result_empty["needs_review"] is True


def test_scrape_day_text_fallback_matches_written_number_words(monkeypatch) -> None:
    from backend.config import load_settings

    monkeypatch.setenv("TICKET_NUMBERS", "630")
    monkeypatch.setenv("TICKET_NUMBER_WORDS", "sechshundertdreißig, elfhundert")
    settings = load_settings(env_file=None)
    assert settings.ticket_number_words == ["sechshundertdreißig", "elfhundert"]

    prose_html = """
    <html><body>
      <article><div class="entry-content">
        <p>Heute gewinnt die Losnummer Sechshundertdreißig einen Gutschein!</p>
      </div></article>
    </body></html>
    """
    session = MagicMock()
    session.get.return_value = _mock_response(200, prose_html)

    result = scrape_day(
        "https://lionshorbsulz.de/2026/12/07/sieben-2026/",
        ticket_numbers=settings.ticket_numbers,
        session=session,
        ticket_words=settings.ticket_number_words,
    )
    assert result["status"] == "text_match"
    assert result["text_fallback"] is True
    assert result["needs_review"] is True
    assert result["text_matches"][0]["ticket_number"] == "sechshundertdreißig"
    assert "Sechshundertdreißig" in result["text_matches"][0]["excerpt"]


def test_scrape_all_days_ignores_non_december_and_out_of_range_posts() -> None:
    from backend.config import Settings
    from backend.scraper import scrape_all_days

    tag_html = """
    <html><body>
      <header class="entry-header"><a href="https://lionshorbsulz.de/2026/11/05/verkaufsstart/">Nov 5</a></header>
      <header class="entry-header"><a href="https://lionshorbsulz.de/2026/10/25/ankuendigung/">Oct 25</a></header>
      <header class="entry-header"><a href="https://lionshorbsulz.de/2026/02/02/gewinnerin/">Feb 2</a></header>
      <header class="entry-header"><a href="https://lionshorbsulz.de/2026/12/25/weihnachten/">Dec 25</a></header>
      <header class="entry-header"><a href="https://lionshorbsulz.de/2025/12/01/vorjahr/">Last Year</a></header>
    </body></html>
    """
    session_empty = MagicMock()
    session_empty.get.return_value = _mock_response(200, tag_html)

    settings = Settings(
        ticket_numbers=[630],
        advent_year=2026,
        base_tag_url="https://lionshorbsulz.de/tag/adventskalender/",
        stop_url="",
        max_pages=1,
        request_timeout=5.0,
    )
    empty_res = scrape_all_days(settings, session=session_empty)
    assert empty_res == {
        "year": 2026,
        "days": [],
        "wins": [],
        "needs_review": [],
    }
    assert session_empty.get.call_count == 2

    # When a valid December 1..24 post exists alongside non-December posts, only it is scraped
    day1_url = "https://lionshorbsulz.de/2026/12/01/tag-1/"
    mixed_tag_html = tag_html.replace(
        "</body>",
        f'<header class="entry-header"><a href="{day1_url}">Dec 1</a></header></body>',
    )
    day1_html = """
    <html><body>
      <table class="has-fixed-layout">
        <tr><th>Sponsor</th><th>Gewinn</th><th>Gewinnzahl</th></tr>
        <tr><td>Bäckerei</td><td>Gutschein</td><td>630</td></tr>
      </table>
    </body></html>
    """
    session_mixed = MagicMock()
    session_mixed.get.side_effect = [
        _mock_response(200, mixed_tag_html),
        _mock_response(404, "Not Found"),
        _mock_response(200, day1_html),
    ]
    mixed_res = scrape_all_days(settings, session=session_mixed)
    assert [d["day"] for d in mixed_res["days"]] == [1]
    assert len(mixed_res["wins"]) == 1
    assert mixed_res["wins"][0]["Gewinnzahl"] == 630
    assert mixed_res["needs_review"] == []
    assert session_mixed.get.call_count == 3


def test_scrape_all_days_discovers_untagged_december_posts_and_handles_same_day_news() -> None:
    from backend.config import Settings
    from backend.scraper import scrape_all_days

    tag_html = """
    <html><body>
      <header class="entry-header"><a href="https://lionshorbsulz.de/2026/11/05/verkaufsstart/">Nov 5</a></header>
    </body></html>
    """
    day1_url = "https://lionshorbsulz.de/2026/12/01/das-erste-tuerchen-ist-offen-1-dezember-2026/"
    day5_news_url = "https://lionshorbsulz.de/2026/12/05/rueckblick-vereinsabend/"
    day5_advent_url = "https://lionshorbsulz.de/2026/12/05/gewinnzahlen-5-dezember/"

    dec_html = f"""
    <html><body>
      <header class="entry-header"><a href="{day5_news_url}">Vereinsabend</a></header>
      <header class="entry-header"><a href="{day5_advent_url}">Türchen 5</a></header>
      <header class="entry-header"><a href="{day1_url}">Türchen 1</a></header>
    </body></html>
    """
    day1_html = """
    <html><body>
      <table class="has-fixed-layout">
        <tr><th>Sponsor</th><th>Gewinn</th><th>Gewinnzahl</th></tr>
        <tr><td>Autofit</td><td>Öl-Service</td><td>230</td></tr>
      </table>
    </body></html>
    """
    day5_news_html = "<html><body><div class='entry-content'><p>Schöner Vereinsabend.</p></div></body></html>"
    day5_advent_html = """
    <html><body>
      <table class="has-fixed-layout">
        <tr><th>Sponsor</th><th>Gewinn</th><th>Gewinnzahl</th></tr>
        <tr><td>Bäckerei</td><td>20 €</td><td>999</td></tr>
      </table>
    </body></html>
    """

    def route_get(url: str, timeout: float = 5.0, allow_redirects: bool = False) -> MagicMock:
        responses = {
            "https://lionshorbsulz.de/tag/adventskalender/": _mock_response(200, tag_html),
            "https://lionshorbsulz.de/2026/12/": _mock_response(200, dec_html),
            day1_url: _mock_response(200, day1_html),
            day5_news_url: _mock_response(200, day5_news_html),
            day5_advent_url: _mock_response(200, day5_advent_html),
        }
        return responses.get(url, _mock_response(404, "Not Found"))

    session = MagicMock()
    session.get.side_effect = route_get

    settings = Settings(
        ticket_numbers=[230],
        advent_year=2026,
        base_tag_url="https://lionshorbsulz.de/tag/adventskalender/",
        stop_url="https://lionshorbsulz.de/2026/12/01/die-ersten-gewinnzahlen-2026/",
        max_pages=2,
        request_timeout=5.0,
    )
    result = scrape_all_days(settings, session=session)
    by_day = {d["day"]: d for d in result["days"]}
    assert sorted(by_day) == [1, 5]
    assert by_day[1]["status"] == "won"
    assert by_day[5]["status"] == "no_win"
    assert by_day[5]["url"] == day5_advent_url
    assert result["wins"][0]["Gewinnzahl"] == 230
    assert result["needs_review"] == []
