# `scrape_all_days` Matched Non-December Posts as Advent Doors

## Symptom
Before December 1 (on November 30, 2026), clicking **„Alle verfügbaren Türchen prüfen“** (`/api/check/all`) unlocked doors `2` and `5` with `"No valid table found"` errors, even though `/api/calendar` correctly showed all 24 doors as locked (`unavailable`).

## Root Cause
1. **Duplicated URL-filtering logic:** `_collect_year_day_urls()` in `backend/main.py` (serving `/api/calendar` and `/api/check/day/{day}`) and `scrape_all_days()` in `backend/scraper.py` (serving `/api/check/all`) filtered tag-archive URLs independently instead of sharing one helper.
2. **Partial fix in `da82af2`:** Commit `da82af2` fixed non-December posts by changing `/{advent_year}/` to `/{advent_year}/12/` in `backend/main.py`, but missed the identical `/{advent_year}/` check in `backend/scraper.py::scrape_all_days`.
3. **Permissive `get_day()` extraction:** `get_day(url)` extracted any `day` in `1..24` regardless of month, turning `2026/11/05/...` into `day=5` and `2026/02/02/...` into `day=2` (and letting `2026/10/25/...` enter `needs_review` with `day=None`).

## Why It Slipped Through Writing & Testing
- **Happy-path-only mocks for `/api/check/all`:** Tests for `scrape_all_days` and `/api/check/all` only mocked `/12/01/` and `/12/02/` URLs and never included realistic WordPress tag-archive posts from earlier months of the same year (`02/02`, `10/25`, `11/05`) or out-of-range days (`12/25`).
- **Single-endpoint regression test:** `da82af2` added `test_calendar_ignores_non_december_posts` for `/api/calendar`, without checking sibling endpoints (`/api/check/all`) or testing `scrape_all_days` directly against non-December posts.
- **No live smoke check of `/api/check/all` against the real tag archive** during that fix, which immediately exposes non-December 2026 posts whenever `STOP_URL` does not exist yet.

## Fix
1. Updated `get_day(url)` in `backend/scraper.py` to return `None` whenever `month != 12`.
2. Extracted `collect_advent_day_urls(urls, advent_year)` in `backend/scraper.py` (strictly requiring `year == advent_year`, `month == 12`, and `1 <= day <= 24`, deduplicated per day) and used it in both `scrape_all_days` and `backend/main.py::_collect_year_day_urls`.
3. Added regression tests in `tests/test_scraper.py` and `tests/test_api.py` covering non-December and out-of-range posts in `scrape_all_days` and `/api/check/all`.

## Prevention Rule
- Never duplicate domain filtering across endpoints and scraper modules — extract one shared helper and call it everywhere.
- Whenever fixing a bug in one endpoint (e.g., `/api/calendar`), audit every sibling endpoint and function touching the same data source (e.g., `/api/check/day/{day}`, `/api/check/all`, `scrape_all_days`) and add regression tests for all of them using realistic mixed/off-season archive fixtures.
