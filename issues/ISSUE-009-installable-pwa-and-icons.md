# ISSUE-009: Installable PWA (`manifest.webmanifest`, Festive Icons, Service Worker & Static Serving)

**Parent Story:** `stories/STORY-006-local-door-persistence-and-pwa.md`
**Requires Automated Tests:** No
**Status:** Done

## Summary
Make the Lions Club Adventskalender web app installable as a Progressive Web App (PWA) in Chrome and on mobile devices (Android/iOS) with custom festive evergreen-and-gold Adventskalender icons, a Web App Manifest, HTML PWA metadata, a minimal Service Worker that keeps `/api/*` strictly network-only, and verified static file/MIME serving in the FastAPI production SPA server.

## Scope & Affected Files
- `frontend/public/manifest.webmanifest` (new)
- `frontend/public/icons/icon-192.png` (new, 192x192)
- `frontend/public/icons/icon-512.png` (new, 512x512)
- `frontend/public/icons/icon-maskable-512.png` (new, 512x512 maskable with safe-zone padding)
- `frontend/public/icons/apple-touch-icon.png` (new, 180x180)
- `frontend/public/sw.js` (new)
- `frontend/index.html` (manifest, theme-color, apple-touch-icon & mobile web app meta tags)
- `frontend/src/main.tsx` (safe Service Worker registration)
- `backend/main.py` (ensure `.webmanifest`, `sw.js`, and `/icons/*` serve with proper MIME types in `serve_spa`)

## Acceptance Criteria
- [x] **Festive Adventskalender PNG Icons (`frontend/public/icons/`):**
  - Generate crisp, valid PNG icons matching the app's evergreen (`#061816` / `#0b2924`) and warm gold (`#fbbf24` / `#1b6b45`) Christmas theme:
    - `icon-192.png` (`192x192`)
    - `icon-512.png` (`512x512`)
    - `icon-maskable-512.png` (`512x512` with centered motif inside the ~80% safe zone so Android adaptive masks never clip key elements)
    - `apple-touch-icon.png` (`180x180`)
- [x] **Web App Manifest (`frontend/public/manifest.webmanifest`):**
  - Valid JSON manifest with `name`: `"Lions Club Horb-Sulz Adventskalender"`, `short_name`: `"Adventskalender"`, `lang`: `"de"`, `start_url`: `"/"`, `scope`: `"/"`, `display`: `"standalone"`, `theme_color`: `"#061816"`, `background_color`: `"#061816"`, and `icons` referencing `/icons/icon-192.png` (`192x192`, `image/png`, `any`), `/icons/icon-512.png` (`512x512`, `image/png`, `any`), and `/icons/icon-maskable-512.png` (`512x512`, `image/png`, `maskable`).
- [x] **HTML Metadata (`frontend/index.html`):**
  - Include `<link rel="manifest" href="/manifest.webmanifest" crossorigin="use-credentials" />`.
  - Include `<meta name="theme-color" content="#061816" />`.
  - Include `<link rel="apple-touch-icon" sizes="180x180" href="/icons/apple-touch-icon.png" />` and mobile web app meta tags (`apple-mobile-web-app-capable`, `apple-mobile-web-app-title`, `apple-mobile-web-app-status-bar-style`), preserving the existing SVG favicon and title.
- [x] **Minimal Service Worker & Registration (`frontend/public/sw.js`, `frontend/src/main.tsx`):**
  - `sw.js` implements `install` (`self.skipWaiting()`), `activate` (`self.clients.claim()`), and a `fetch` handler satisfying Chrome's PWA installability criteria.
  - Requests under `/api/` (and non-`GET` requests) are **strictly un-cached / network-only** (never served from cache), ensuring scraping and winner results are always fresh.
  - `frontend/src/main.tsx` registers `/sw.js` on `"serviceWorker" in navigator` in production (`import.meta.env.PROD`), catching any registration errors silently so unsupported or restricted contexts never break rendering.
- [x] **Backend Production Static Serving & MIME Types (`backend/main.py`):**
  - Ensure `serve_spa` serves `/manifest.webmanifest` with `application/manifest+json` (not `application/octet-stream` or falling back to `index.html`), `/sw.js` with JavaScript MIME type (`application/javascript` / `text/javascript`, ideally `Cache-Control: no-cache`), and `/icons/*.png` with `image/png`.
  - Ensure existing security headers / CSP in `backend/main.py` permit same-origin manifest and service worker loading (`manifest-src 'self'`, `worker-src 'self'` if CSP is set).

## Edge Cases Considered
- **Protected deployments / tunnels:** `crossorigin="use-credentials"` on the manifest link ensures Chrome sends session/access cookies when fetching `/manifest.webmanifest`.
- **Stale scraping results:** Bypassing `/api/*` completely in `sw.js` prevents cached API responses from hiding newly published Advent calendar doors.
- **Minimal Linux/Docker `mimetypes`:** Explicit media-type handling for `.webmanifest` prevents `FileResponse` from falling back to `application/octet-stream`.

## Definition of Done
- `npm run build` in `frontend/` bundles `dist/manifest.webmanifest`, `dist/sw.js`, and `dist/icons/*.png` cleanly.
- Existing backend tests (`pytest`) continue to pass.
- Manual check via built SPA served by FastAPI confirms manifest, icons, and service worker load with valid HTTP 200 and expected `Content-Type` headers, and Chrome shows the app install prompt/icon.

## Resolution Notes
- Created `frontend/public/manifest.webmanifest` with German metadata, `#061816` theme/background colors, `standalone` display, and 192x192 / 512x512 / 512x512 maskable PNG icons.
- Created `frontend/public/sw.js` with `install` (`self.skipWaiting()`), `activate` (`self.clients.claim()`), and a `fetch` handler that passes non-`GET`, cross-origin, and `/api/*` requests directly through without caching and forwards same-origin GET requests via `fetch(request)`.
- Updated `frontend/index.html` with `manifest.webmanifest` (`crossorigin="use-credentials"`), `theme-color`, `apple-touch-icon`, and mobile web app meta tags while keeping the existing SVG favicon and title.
- Updated `frontend/src/main.tsx` to register `/sw.js` on `window` `load` in `import.meta.env.PROD` when `"serviceWorker" in navigator`, catching errors silently.
- Updated `serve_spa` in `backend/main.py` to serve `.webmanifest` as `application/manifest+json`, `sw.js` as `application/javascript` with `Cache-Control: no-cache`, and `icons/*.png` as `image/png`. Confirmed `SECURITY_HEADERS` defines no restrictive CSP.
- Verified `npm --prefix frontend run build` outputs `frontend/dist/manifest.webmanifest`, `frontend/dist/sw.js`, and `frontend/dist/icons/` (`apple-touch-icon.png`, `icon-192.png`, `icon-512.png`, `icon-maskable-512.png`), and `.\.venv\Scripts\python.exe -m pytest tests/ -q` passed (`18 passed`).
