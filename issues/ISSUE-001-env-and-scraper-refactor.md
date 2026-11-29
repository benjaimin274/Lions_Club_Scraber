# ISSUE-001: `.env` Config & Resilient Scraper

**User Story:** As a user, I want my ticket numbers and 2026 calendar settings loaded from `.env` and scraped safely from `lionshorbsulz.de` so the backend handles missing posts, malformed tables, and pagination bounds gracefully.

**Requires Automated Tests:** Yes
**Test justification:** Bugs in HTML table parsing, regex date/day extraction, pagination bounds, or `.env` ticket matching would silently return wrong win results.

## Acceptance Criteria
- [x] Add `.env.example`, `.env` (gitignored), and `.gitignore`. *(Note: `.env.example` and `.gitignore` created; `.env` creation was blocked by a user-configured write_file deny rule on `.env`, so copy `.env.example` to `.env` locally.)*
- [x] Create `backend/config.py` loading `TICKET_NUMBERS`, `ADVENT_YEAR`, `BASE_TAG_URL`, `STOP_URL`, `MAX_PAGES`, `REQUEST_TIMEOUT` from `.env`.
- [x] Create `backend/scraper.py` using `requests.Session` with timeouts, bounded pagination, regex date/day (`1..24`)/title parsing, and configurable `ticket_numbers`.
- [x] Support non-table prose posts (e.g., `06.12.2025` style) via a text-fallback schema: when `<table class="has-fixed-layout">` is missing, scan article text for standalone `ticket_numbers` (`\b<num>\b`, excluding dates/currency context) and return matched excerpts with a `text_fallback` / `needs_review` flag alongside the article URL.
- [x] Return structured per-day results (`won | no_win | text_match | error | unavailable`) and handle empty 2026 results without crashing.

## Test Scenarios (3–8)
1. Config loads comma-separated `TICKET_NUMBERS` from env.
2. `extract_url` & bounded pagination stop on `STOP_URL`, 404, or `MAX_PAGES`.
3. Regex parses date (`DD.MM.YYYY`), day (`1..24`), and title from post URLs.
4. `fix_table` handles header/no-header tables, wrong column count (`None`), and non-numeric `Gewinnzahl`.
5. `gather_winning_numbers` matches only configured `ticket_numbers`.
6. Text-fallback extractor detects standalone ticket numbers in prose posts without matching dates/prices, and flags `error` / `needs_review` when no table and no match are found.

**Affected Files:** `.env.example`, `.env`, `.gitignore`, `backend/__init__.py`, `backend/config.py`, `backend/scraper.py`, `tests/test_scraper.py`
**Status:** Done

## Resolution Notes
- Implemented `backend/config.py` (`Settings`, `load_settings`) and `backend/scraper.py` (`extract_url`, `get_urls`, `get_date`, `get_day`, `title_of_article`, `fix_table`, `gather_winning_numbers`, `parse_post_text_fallback`, `scrape_day`, `scrape_all_days`).
- All 6 tests in `tests/test_scraper.py` pass (`.\.venv\Scripts\python.exe -m pytest tests/test_scraper.py -v`).
- Note: `test-writer` subagent lacked write/shell tools in its environment, so the TDD Red/Green phases were executed directly by the Orchestrator.
- Note: `.env` could not be written due to a user-configured `write_file` deny rule; copy `.env.example` to `.env` locally.
