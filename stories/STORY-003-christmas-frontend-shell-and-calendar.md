# ISSUE-003: Christmas Frontend Shell & 24-Door Advent Calendar

**User Story:** As a user, I want a festive Christmas-themed React + Tailwind UI with snowfall, twinkling fairy lights, and an interactive 24-door Advent calendar so I can see each day's status at a glance.

**Requires Automated Tests:** No

## Acceptance Criteria
- [ ] Scaffold `frontend/` with Vite + React + TypeScript + Tailwind CSS.
- [ ] Apply Christmas theme (deep evergreen/midnight palette, gold & cranberry accents, festive headings).
- [ ] Add `<Snowfall />` overlay and `<FairyLights />` twinkling header garland.
- [ ] Add action bar ("Heutigen Tag prüfen", "Alle 24 Türchen auswerten", total wins banner, year badge from `/api/config`).
- [ ] Render interactive 24-door grid (`1`–`24`) with distinct visual states: `unavailable`, `unchecked`, `no_win`, `won` (gold glow + badge), and `error`.
- [ ] `npm --prefix frontend run build` succeeds without errors.

**Affected Files:** `frontend/`
**Status:** Ready for Feature Coder
