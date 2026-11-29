# STORY-006: Account-Free Local Door Persistence & Installable PWA

**User Story:** Als Benutzer möchte ich, dass meine geöffneten bzw. ausgewerteten Türchen lokal gespeichert werden, damit ich beim erneuten Öffnen der App Dinge nicht wiederholen muss — **ohne** einen Account anlegen zu müssen. Außerdem möchte ich die Website in Chrome (und auf mobilen Geräten) als App mit einem schönen Adventskalender-Icon installieren („herunterladen“) können.

## Architectural Decisions & Scope
1. **Lightweight-Persistenz ohne Account (`localStorage`):**
   - Kein Backend-User-System, keine Datenbank, kein Login.
   - Geprüfte Türchen-Zustände (`status`, `wins`, `textMatches`, `needsReview`, `title`, `url`, `date`) werden im Browser in `localStorage` gespeichert.
   - Der Storage-Key wird pro Jahr (`config.year`) und konfigurierten Losnummern (`config.ticket_numbers`) versioniert aufgebaut (z. B. `lions-adventskalender:v1:<year>:<tickets>`), damit alte Jahrgänge oder geänderte `.env`-Lose keine veralteten Treffer anzeigen.
   - Beim initialen Laden (`loadInitialData` in `frontend/src/App.tsx`) werden für alle laut `/api/calendar` weiterhin verfügbaren Tage die gespeicherten Ergebnisse wiederhergestellt. Ein erneutes Prüfen einzelner Tage oder aller 24 Türchen überschreibt den gespeicherten Stand sauber.
   - Defensive Fehlerbehandlung (`try/catch`, Schema-Validierung) stellt sicher, dass Private-Mode, volles Storage oder korruptes JSON die App niemals blockieren.
   - Optionaler, unaufdringlicher Reset („Gespeicherte Türchen zurücksetzen“), um den lokalen Browser-Stand bei Bedarf löschen zu können.

2. **Installierbare Progressive Web App (PWA) mit eigenem Icon:**
   - **Web App Manifest (`frontend/public/manifest.webmanifest`):** `name`, `short_name`, `start_url: "/"`, `display: "standalone"`, `theme_color: "#061816"`, `background_color: "#061816"` und passende Icons (`192x192`, `512x512`, `maskable`).
   - **Schöne Weihnachts-/Adventskalender-Icons (`frontend/public/icons/`):** Hochauflösende PNG-Icons (`192x192`, `512x512`, `maskable` 512x512 sowie `apple-touch-icon` `180x180`) im Evergreen/Gold/Festive-Design passend zur App.
   - **HTML-Metadaten (`frontend/index.html`):** `<link rel="manifest" href="/manifest.webmanifest" crossorigin="use-credentials" />`, `<meta name="theme-color" content="#061816" />` und `<link rel="apple-touch-icon" ... />`.
   - **Minimaler Service Worker (`frontend/public/sw.js` + Registrierung in `frontend/src/main.tsx`):** Erfüllt die Chrome-Installationskriterien („Als App installieren“), lässt aber `/api/*`-Requests vollständig un-gecacht (Network-only), damit Scraping-/Gewinndaten immer frisch bleiben.
   - **Backend-Kompatibilität (`backend/main.py`):** Sicherstellen, dass `manifest.webmanifest`, `sw.js` und `/icons/*` beim Production-SPA-Serving mit korrekten Content-Types ausgeliefert werden.

