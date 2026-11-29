# ISSUE-004: Day Detail Modal, Sound Toggle & Legacy Cleanup

**User Story:** As a user, I want to click any Advent door to open a festive prize modal with optional chime sounds, and have obsolete Streamlit files removed from the repo.

**Requires Automated Tests:** No

## Acceptance Criteria
- [ ] Clicking an available door animates it open, calls `/api/check/day/{day}` (cached in state), and opens a Day Detail Modal showing date, article link, and winning table (`Sponsor`, `Gewinn`, `Gewinnzahl`) or friendly no-win/error state.
- [ ] Add Web Audio API `<SoundToggle />` (muted by default; plays gentle chime on door open and celebratory chord on win).
- [ ] Remove legacy `backend.py`, `streamlit_app.py`, and `table_manipulation.py` (replaced by `backend/` and `tests/`).
- [ ] Verify full flow in browser (`http://localhost:5173` + `http://localhost:8000`) and ensure `pytest` + `npm --prefix frontend run build` pass.

**Affected Files:** `frontend/src/`, `backend.py` (delete), `streamlit_app.py` (delete), `table_manipulation.py` (delete)
**Status:** Ready for Feature Coder
