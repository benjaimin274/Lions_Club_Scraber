# ISSUE-008: Account-Free `localStorage` Door Persistence

**Parent Story:** `stories/STORY-006-local-door-persistence-and-pwa.md`
**Requires Automated Tests:** No
**Status:** Done

## Summary
Persist evaluated Advent calendar door states in the browser's `localStorage` without requiring user accounts, login, or backend storage. When the user reopens or refreshes the app, previously checked doors for the active `advent_year` and configured `ticket_numbers` are restored automatically for doors still reported as available by `/api/calendar`.

## Scope & Affected Files
- `frontend/src/utils/doorStorage.ts` (new helper module)
- `frontend/src/App.tsx` (restore on `loadInitialData`, persist after `handleCheckDay` / `handleCheckAll`, and expose reset action)

## Acceptance Criteria
- [x] **Versioned & Scoped Storage Key (`frontend/src/utils/doorStorage.ts`):**
  - Build a deterministic storage key from `config.advent_year` and `config.ticket_numbers` (sorted numerically ascending and joined, e.g. `lions-adventskalender:v1:<advent_year>:<sorted_tickets>` or `none` when empty) so changing the Advent year or `.env` ticket numbers never restores stale hits.
- [x] **Persisted Door Payload & Schema Validation:**
  - Persist only checked/evaluated doors (`status` in `"won" | "no_win" | "text_match" | "error"`), storing `day`, `status`, `wins`, `textMatches`, `needsReview`, `error`, `title`, `url`, and `date` (never transient `loading: true`).
  - Wrap all `window.localStorage` reads, writes, and removals in `try/catch` so Private/Incognito mode, disabled storage, or `QuotaExceededError` never crash or block the app.
  - Validate parsed JSON on read (expected version, valid `day` `1..24`, valid `DayCheckStatus`, array/boolean/string field guards); discard or ignore corrupt/malformed entries safely.
- [x] **Initial Load Merge (`frontend/src/App.tsx` -> `loadInitialData`):**
  - Fetch `fetchConfig()` and `fetchCalendar()` as before, then load saved doors for `(cfg.advent_year, cfg.ticket_numbers)`.
  - For each day `1..24`: if `/api/calendar` marks `summary.available === false`, keep `status: "unavailable"` and `available: false` (do not restore stale saved state over an unavailable day).
  - If `summary.available === true` and a valid saved entry exists for `day`, restore `status`, `wins`, `textMatches`, `needsReview`, `error`, and prefer fresh `summary.date` / `summary.title` / `summary.url` (falling back to saved values if needed) with `loading: false`.
- [x] **Save on Single & Bulk Checks (`handleCheckDay`, `handleCheckAll`):**
  - Whenever `handleCheckDay` updates a door or `handleCheckAll` finishes evaluating doors, persist the updated checked doors to `localStorage` using the active `config` (overwriting any previous saved state for those doors).
- [x] **Unobtrusive Local Reset Control (German UI):**
  - Provide an unobtrusive German button/action (e.g., „Gespeicherte Türchen zurücksetzen“) that clears the `localStorage` entry for the current config key, resets all currently available doors back to `"unchecked"` (clearing `wins`, `textMatches`, `needsReview`, `error`) while keeping unavailable doors `"unavailable"`, and displays a clear German status message (e.g., „Gespeicherter Türchen-Stand zurückgesetzt.“).

## Edge Cases Considered
- **Changed `.env` tickets or new `ADVENT_YEAR`:** Different storage key automatically isolates old results without needing manual migration.
- **Corrupt `localStorage` or Private Browsing:** Gracefully falls back to in-memory state with no console crash or UI error banner.
- **Re-checking a previously saved door or clicking „Alle prüfen“:** `forceRefresh = true` / bulk check overwrites the persisted door entry cleanly.

## Definition of Done
- TypeScript compiles cleanly (`npm run build` in `frontend/` succeeds without errors).
- Manual verification confirms checked doors survive page reloads for the same `advent_year` + `ticket_numbers`, reset clears persisted state, and changing `ticket_numbers` starts fresh.

## Resolution Notes
- Created `frontend/src/utils/doorStorage.ts` with `buildDoorStorageKey`, `isCheckedDoorStatus`, `loadSavedDoors`, `saveDoors`, and `clearSavedDoors` using versioned scoped keys (`lions-adventskalender:v1:<advent_year>:<sorted_tickets>`), defensive `try/catch` guards around `window.localStorage`, and strict runtime payload validation.
- Updated `frontend/src/App.tsx` to merge valid saved doors into available days during `loadInitialData`, persist updated checked doors in `handleCheckDay` and `handleCheckAll`, and provide an unobtrusive „Gespeicherte Türchen zurücksetzen“ button (`handleResetSavedDoors`) that clears the active `localStorage` key and resets available doors to `"unchecked"`.
- Verified with `npm --prefix frontend run build` (`tsc -b && vite build` passed) and `.\.venv\Scripts\python.exe -m pytest tests/ -q` (`18 passed`).
