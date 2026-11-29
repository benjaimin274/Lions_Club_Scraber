# ISSUE-002: FastAPI REST Backend Server

**User Story:** As a frontend client, I want a normal FastAPI HTTP server with REST endpoints for calendar status and day/all-days checks so I can replace Streamlit cleanly.

**Requires Automated Tests:** Yes
**Test justification:** Core API contracts (`/api/calendar`, `/api/check/today`, `/api/check/day/{day}`, `/api/check/all`) must return valid schemas and HTTP errors for invalid days or empty 2026 data.

## Acceptance Criteria
- [x] Create `backend/main.py` with FastAPI app and CORS enabled for `http://localhost:5173`.
- [x] Implement `GET /api/health` and `GET /api/config`.
- [x] Implement `GET /api/calendar` (24-day overview), `GET /api/check/today`, `GET /api/check/day/{day}` (`1..24`), and `GET /api/check/all`.
- [x] Update `requirements.txt` with `fastapi`, `uvicorn[standard]`, `python-dotenv`, `pytest`, `httpx`, and remove `streamlit`.

## Test Scenarios (3–8)
1. `GET /api/health` and `GET /api/config` return expected JSON.
2. `GET /api/calendar` returns 24 day slots (even when no 2026 posts exist yet).
3. `GET /api/check/day/{day}` returns wins for valid day and `422`/`400` for out-of-range day (`0`, `25`).
4. `GET /api/check/today` and `GET /api/check/all` aggregate wins and extraction errors from mocked scraper responses.

**Affected Files:** `backend/main.py`, `requirements.txt`, `tests/test_api.py`
**Status:** Done

## Resolution Notes
- Implemented `backend/main.py` with FastAPI, `CORSMiddleware` (`http://localhost:5173`), per-request `load_settings()` dependency, and all REST endpoints (`/api/health`, `/api/config`, `/api/calendar`, `/api/check/today`, `/api/check/day/{day}`, `/api/check/all`).
- Updated `requirements.txt` to include `fastapi==0.165.0`, `uvicorn[standard]==0.55.0`, `python-dotenv==1.2.4`, `pytest==9.2.0`, `httpx==0.29.0`, and removed `streamlit`.
- Verified `tests/test_api.py` (5 passed) and full test suite `tests/` (11 passed).

