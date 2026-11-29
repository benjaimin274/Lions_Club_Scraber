# ISSUE-004: Day Detail Modal, Sound Toggle & Local Testable Demo

**User Story:** As a user, I want to tap any available Advent door to see a festive opening animation and a mobile-friendly German Day Detail Modal with optional chime sounds, plus a clean locally testable demo mode with 3 clickable doors (1 with a win).

**Requires Automated Tests:** No

## Acceptance Criteria
- [x] Clicking an available door animates it open, calls `/api/check/day/{day}` (cached in state when already checked so repeat taps open the modal immediately without redundant requests), and opens a mobile-friendly German Day Detail Modal showing the date, article link (`lionshorbsulz.de`), and winning table (`Sponsor`, `Gewinn`, `Gewinnzahl`), or friendly `no_win` / `text_match` (with excerpt) / `error` state.
- [x] Add Web Audio API `<SoundToggle />` in the header (muted by default; plays a gentle chime on door open and a celebratory chord on win).
- [x] Update `?demo=1` in `frontend/src/api/demoData.ts` to provide a clean locally testable version with **3 clickable doors** (`1..3`, with Day 1 as a win and Days 2–3 as non-winning/other states; Doors 4–24 locked).
- [x] Legacy `backend.py`, `streamlit_app.py`, and `table_manipulation.py` are removed from the repository.
- [x] Verify full flow in browser (`http://localhost:5173/?demo=1` + `http://localhost:8000`) and ensure `pytest` + `npm --prefix frontend run build` pass.

**Affected Files:** `frontend/src/`
**Status:** Done

## Resolution Notes
- Added Web Audio API helper (`frontend/src/utils/sound.ts`) and `<SoundToggle />` (`frontend/src/components/SoundToggle.tsx`), muted by default.
- Added door-open animation (`animate-door-open` in `frontend/src/index.css` & `frontend/src/components/AdventDoor.tsx`) and state caching with manual refresh (`Erneut prüfen`) in `frontend/src/App.tsx`.
- Added mobile-friendly German `<DayDetailModal />` (`frontend/src/components/DayDetailModal.tsx`) supporting `Escape`, backdrop click, `won` table/cards, `no_win`, `text_match`, and `error` states.
- Updated `frontend/src/api/demoData.ts` (`DEMO_AVAILABLE_DAYS = 3`, Day 1 `won`, Days 2–3 `no_win`, Doors 4–24 locked).
- Verified `npm --prefix frontend run build` and `pytest tests/ -q` (11 passed).
- Verified live in Chrome (`390x844` mobile viewport) on `http://localhost:5173/?demo=1`: zero console errors, zero 404s, 3 clickable doors / 21 disabled doors, SoundToggle (`Ton aus` -> `Ton an`), and Door 1 (`won`) & Door 2 (`no_win`) modals.
