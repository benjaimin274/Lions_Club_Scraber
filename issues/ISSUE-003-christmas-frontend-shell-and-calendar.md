# ISSUE-003: Christmas Frontend Shell & 24-Door Advent Calendar

**User Story:** As a user, I want a festive, smartphone-optimized German Christmas UI with falling snow, twinkling fairy lights, a snowy winter-village path (with snowmen, Santa, and Christmas trees), and an interactive 24-door Advent calendar so I can see each day's status at a glance.

**Requires Automated Tests:** No

## Acceptance Criteria
- [x] Scaffold `frontend/` with Vite + React + TypeScript + Tailwind CSS, with Vite dev proxy `/api` → `http://localhost:8000` (and clean fallback/error handling).
- [x] Mobile-first German Christmas theme (deep evergreen/midnight palette, gold & cranberry accents, festive headings) optimized for smartphones.
- [x] Add `<Snowfall />` animated falling snow overlay and `<FairyLights />` twinkling header garland.
- [x] Add compact festive header & action bar: title („Lions Club Horb-Sulz Adventskalender“), year badge & configured `Losnummern` from `/api/config`, total wins banner, and action buttons („Heutigen Tag prüfen“, „Alle 24 Türchen auswerten“).
- [x] Render an interactive 24-door (`1`–`24`) snowy winter path / village walk scene with 2–3 organically offset doors per row on mobile, large touch targets, and illustrated SVG Christmas elements (Schneemänner, Nikolaus, Weihnachtsbaum, verschneite Häuschen/Tannen).
- [x] Doors unlock strictly by availability on `lionshorbsulz.de` (from `/api/calendar`); locked (`unavailable`) doors cannot be opened.
- [x] Keep doors icon-only (no verbose text on doors — only the day number + clear icon/visual state for `unavailable`, `unchecked`, `no_win`, `won` with gold glow & win count badge, and `error`/`text_match`). Tapping an available door calls `/api/check/day/{day}` and updates its state.
- [x] `npm --prefix frontend run build` succeeds without errors.

## Resolution Notes
- Scaffolded `frontend/` with Vite + React 19 + TypeScript + Tailwind CSS v4 (`@tailwindcss/vite`) and configured `/api` proxy to `http://localhost:8000` in `frontend/vite.config.ts`.
- Implemented typed API client (`frontend/src/api/client.ts`, `frontend/src/types/api.ts`) matching `backend/main.py` & `backend/scraper.py`.
- Built `<Snowfall />`, `<FairyLights />`, custom Christmas SVG illustrations (`SnowmanSvg`, `SantaSvg`, `ChristmasTreeSvg`, `SnowyCottageSvg`, `PineTreeSvg`), icon-only `<AdventDoor />`, `<WinterVillagePath />`, and `<App />`.
- Verified `npm --prefix frontend run build` (`tsc -b && vite build`) and `.\.venv\Scripts\python.exe -m pytest tests/ -q` (`11 passed`).

**Affected Files:** `frontend/`
**Status:** Done
