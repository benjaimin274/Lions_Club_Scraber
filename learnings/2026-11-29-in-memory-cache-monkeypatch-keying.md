# In-Memory TTL Cache Keying Across Monkeypatched Tests

## Symptom
After adding an in-memory TTL cache to `backend/main.py`, `tests/test_api.py::test_check_day_valid_and_out_of_range` failed (`assert 'unavailable' == 'won'`) when run after `tests/test_api.py::test_calendar_returns_24_slots_when_no_posts_exist`, even though both tests monkeypatched `requests.Session.get` and `id(get_urls)` was in the cache key.

## Root Cause
1. `_collect_year_day_urls` populated a shared cache entry for tag-page results during the first test, and `tests/test_api.py` monkeypatches `requests.Session.get` rather than `backend.main.get_urls`. Because `id(get_urls)` stayed unchanged, the second test received the stale empty dict from the first test's mock.
2. Relying on raw `id(fn)` integers in a persistent cache key also risks CPython address reuse after a test's local mock function is garbage-collected.

## Fix
1. Added `requests.Session.get` (via `_callable_token`) alongside `get_urls`, `scrape_day`, and `scrape_all_days` in `_settings_cache_key` and the `_collect_year_day_urls` cache key.
2. Stored the hashable callable object itself (`_callable_token`) rather than only `id(fn)` so CPython cannot recycle the memory address while the entry remains cached.

## Prevention Rule
Whenever an in-memory cache can outlive individual unit tests on a shared module-level `app`, include all relevant mockable boundary callables (including `requests.Session.get`) in the cache key using object references (or `clear_scrape_cache()` in test teardown) rather than raw `id()` integers alone.
