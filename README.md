# Lions Club Adventskalender

Web-App zum automatischen Abfragen und Prüfen der täglichen Gewinnzahlen des **Lions Club Horb-Sulz Adventskalenders** für hinterlegte Losnummern.  
Bestehend aus einem **FastAPI-Backend** (`backend/`), einem **React/Vite/Tailwind-Frontend** (`frontend/`) sowie einer gehärteten **Docker-Sandbox** für das sichere Self-Hosting auf einem Heimserver.

---

## 1. Projektüberblick & Lokale Entwicklung

### Voraussetzungen
- Python 3.12 (mit virtueller Umgebung `.venv`)
- Node.js 22 & npm (für das Frontend)
- Optional: Docker & Docker Compose v2 für Container-Deployment

### Konfiguration vorbereiten
```bash
cp .env.example .env
```
In `.env` mindestens `TICKET_NUMBERS` (komma-separierte Losnummern) und `ADVENT_YEAR` anpassen.

### Backend lokal starten
```powershell
# Virtuelle Umgebung aktivieren / Python aus .venv verwenden
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend lokal starten (Dev-Server mit API-Proxy)
```powershell
npm --prefix frontend install
npm --prefix frontend run dev
```
Das Frontend ist anschließend unter `http://localhost:5173` erreichbar (API-Anfragen an `/api/*` werden im Dev-Modus an `http://127.0.0.1:8000` weitergeleitet).  
Im Produktions-Build (`npm --prefix frontend run build`) liefert FastAPI das fertige Bundle unter `frontend/dist` direkt über denselben Origin aus.

### Automatisierte Tests ausführen
```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

---

## 2. Defense-in-Depth Sicherheitsarchitektur

Die Anwendung ist so konzipiert, dass sie **sicher auf einem privaten Heimserver (z. B. neben bereits laufenden privaten Tailscale-Diensten)** betrieben werden kann, ohne das Heimnetzwerk oder andere Dienste zu gefährden:

| Schutzebene | Maßnahme | Wirkung |
|---|---|---|
| **Netzwerk / Router** | Keine Router-Portfreigabe, ausgehender Tunnel (`cloudflared` oder Tailscale Sidecar) | Keine offene IP/Port-Angriffsfläche am Internet-Router |
| **Host-Bindung** | `127.0.0.1:8000:8000` in `docker-compose.yml` | App ist niemals direkt im LAN/auf `0.0.0.0` exponiert |
| **Container-Isolation** | Eigenes Docker-Bridge-Netz `advent_net`, keine Host-Volume-Mounts, kein `network_mode: host` | App-Container hat keinen Zugriff auf Host-Dateisystem, Host-Sockets oder Host-Tailscale |
| **Unprivilegierter User** | Non-Root `USER 10001:10001`, `cap_drop: ["ALL"]`, `no-new-privileges:true` | Keine Linux-Capabilities, keine Rechteausweitung im Container |
| **Read-Only Root-FS** | `read_only: true`, kleines `tmpfs` (`/tmp`, `noexec,nosuid,size=32m`) | Verhindert Persistenz oder Nachladen ausführbarer Dateien |
| **Ressourcen-Limits** | `mem_limit: 256m`, `cpus: 0.5`, `pids_limit: 64` | Begrenzt DoS-Auswirkungen (Speicher-/Fork-Bomb-Schutz) |
| **HTTP Basic Auth** | Optionales `APP_PASSWORD` (und optional `APP_USERNAME`) mit Timing-sicherem Vergleich | Schützt UI und `/api/*` (außer `/api/health`) vor unbefugtem Zugriff |
| **Anti-Amplification Cache** | In-Memory-TTL-Cache (`CACHE_TTL_SECONDS=600`) mit Per-Key-Locking | Verhindert, dass viele Besucher die Quell-Website überlasten |
| **Per-IP Rate-Limiting** | Sliding-Window-Limiter (`RATE_LIMIT_PER_MINUTE=30`) + `TRUST_PROXY_HEADERS=true` | Begrenzt Anfragen je echter Client-IP (`CF-Connecting-IP` / `X-Forwarded-For`) |
| **SSRF-Schutz** | `ALLOWED_SCRAPE_HOSTS` Allowlist + HTTPS-Validierung ohne unsichere Redirects | Verhindert Zugriffe auf interne LAN-/Metadata-Adressen über manipulierte URLs |
| **API- & Browser-Hardening** | `ENABLE_DOCS=false` (`/docs`, `/redoc`, `/openapi.json` aus), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `X-Robots-Tag: noindex, nofollow`, `--no-server-header` | Minimiert Fingerprinting, Clickjacking und Suchmaschinen-Indexierung |

---

## 3. Option A: Öffentliches Hosting via isoliertem Tailscale Funnel Sidecar

Diese Option nutzt einen **eigenständigen Sidecar-Container** (`tailscale-funnel`) im Userspace-Modus (`TS_USERSPACE=true`) innerhalb des internen Docker-Netzes `advent_net`.

> **Wichtig – strikte Trennung vom Host-Tailscale:**  
> Der Sidecar-Container nutzt **kein** `network_mode: host` und mountet **nicht** `/var/run/tailscale/tailscaled.sock` oder `/var/lib/tailscale` des Hosts. Er meldet sich als eigenes, isoliertes Gerät mit eigenem Tag im Tailnet an. Bestehende private Dienste auf dem Host bleiben dadurch vollständig unberührt und vom öffentlichen Funnel getrennt.

### Schritt 1: MagicDNS & HTTPS im Tailscale Admin Panel aktivieren
1. Öffne das [Tailscale Admin Panel](https://login.tailscale.com/admin/dns).
2. Aktiviere **MagicDNS** und **HTTPS Certificates**.

### Schritt 2: Isoliertes ACL-Tag & Funnel-Berechtigung konfigurieren
Ergänze in der Tailscale ACL (`Access Controls`) ein eigenes Tag (z. B. `tag:adventskalender-funnel`), das **nur** für diesen Sidecar bestimmt ist und keinen Zugriff auf deine übrigen privaten Geräte erhält:

```jsonc
{
  "tagOwners": {
    "tag:adventskalender-funnel": ["autogroup:admin"]
  },
  "nodeAttrs": [
    {
      "target": ["tag:adventskalender-funnel"],
      "attr": ["funnel"]
    }
  ],
  "acls": [
    // Der Funnel-Container darf nicht auf andere Geräte im Tailnet zugreifen.
    // Bestehende Admin-/Client-Regeln erlauben bei Bedarf Zugriff auf das eigene Netz.
  ]
}
```

### Schritt 3: Auth-Key erstellen
1. Gehe im Tailscale Admin Panel auf **Settings -> Keys -> Generate auth key**.
2. Aktiviere **Reusable** (oder nutze einmalig mit persistentem Docker-Volume `tailscale_funnel_state`) und weise das Tag `tag:adventskalender-funnel` zu.

### Schritt 4: `.env` konfigurieren
Setze in deiner `.env` auf dem Server:
```dotenv
APP_PASSWORD=ein-langes-sicheres-passwort
TRUST_PROXY_HEADERS=true
ALLOWED_ORIGINS=https://adventskalender.<dein-tailnet>.ts.net
TS_AUTHKEY=tskey-auth-...
TS_HOSTNAME=adventskalender
```

### Schritt 5: Starten & prüfen
```bash
docker compose --profile funnel up -d --build
docker compose --profile funnel ps
curl -fsS http://127.0.0.1:8000/api/health
```
Die App ist anschließend öffentlich über `https://<TS_HOSTNAME>.<dein-tailnet>.ts.net` erreichbar. Die deklarative Konfiguration liegt in `deploy/tailscale/funnel.json` und leitet `${TS_CERT_DOMAIN}:443` intern an `http://app:8000` weiter.

---

## 4. Option B: Öffentliches Hosting via Cloudflare Tunnel

Diese Option erfordert keine Änderung an deiner Tailscale-ACL und nutzt einen offiziellen, gehärteten `cloudflared`-Container (`read_only: true`, `cap_drop: ["ALL"]`, `mem_limit: 128m`).

### Schritt 1: Tunnel in Cloudflare Zero Trust anlegen
1. Öffne das [Cloudflare Zero Trust Dashboard](https://one.dash.cloudflare.com/).
2. Navigiere zu **Networks -> Tunnels -> Create a tunnel** (Typ: **Cloudflared**).
3. Kopiere das angezeigte `TUNNEL_TOKEN`.
4. Lege unter **Public Hostname** eine Route auf deine Domain/Subdomain (z. B. `adventskalender.deine-domain.de`) mit folgendem Ziel-Service an:
   - **Type:** `HTTP`
   - **URL:** `app:8000` (so entsteht `http://app:8000` im internen Docker-Netz `advent_net`).

### Schritt 2: `.env` konfigurieren
```dotenv
APP_PASSWORD=ein-langes-sicheres-passwort
TRUST_PROXY_HEADERS=true
ALLOWED_ORIGINS=https://adventskalender.deine-domain.de
TUNNEL_TOKEN=eyJhIjoi...
```

### Schritt 3: Starten & prüfen
```bash
docker compose --profile cloudflare up -d --build
docker compose --profile cloudflare ps
curl -fsS http://127.0.0.1:8000/api/health
```
Die App ist nun über deine konfigurierte Cloudflare-HTTPS-Domain erreichbar (`CF-Connecting-IP` wird durch `TRUST_PROXY_HEADERS=true` für das Rate-Limiting ausgewertet).

---

## 5. Automatisches GitHub Actions Redeploy (CI/CD)

Der Workflow `.github/workflows/ci-deploy.yml` automatisiert Tests und Deployment in zwei Stufen:
1. **`test`-Job** (läuft bei jedem `push` auf `main` sowie jedem `pull_request`):
   - Installiert `requirements.txt` in Python 3.12 und führt `pytest tests/ -v` aus.
   - Installiert Frontend-Abhängigkeiten (`npm --prefix frontend ci`) und prüft den Produktions-Build (`npm --prefix frontend run build`).
2. **`deploy`-Job** (`needs: test`, läuft **nur** bei Push auf `main` und wenn die Repository-Variable `DEPLOY_ENABLED == 'true'` gesetzt ist):
   - Verbindet den GitHub-Runner über **Tailscale OAuth** (`tailscale/github-action@v3` mit Tag `tag:ci`) temporär mit dem Tailnet — **ohne Port 22 im Internet zu öffnen**.
   - Führt per SSH auf dem Heimserver `git pull --ff-only`, `docker compose [--profile ...] up -d --build --remove-orphans` und `docker image prune -f` aus.

### Einrichtung Schritt für Schritt

#### 1. Tailscale OAuth & ACL-Tag `tag:ci` einrichten
In der Tailscale ACL:
```jsonc
{
  "tagOwners": {
    "tag:ci": ["autogroup:admin"]
  },
  "acls": [
    {
      "action": "accept",
      "src": ["tag:ci"],
      "dst": ["<TAILSCALE-IP-ODER-TAG-DES-HEIMSERVERS>:22"]
    }
  ]
}
```
Anschließend unter **Settings -> OAuth clients -> Generate OAuth client** einen Client mit Scope `devices:core` (Write) und zugewiesenem Tag `tag:ci` erstellen.

#### 2. GitHub Repository Secrets & Variables anlegen
Unter **GitHub Repo -> Settings -> Secrets and variables -> Actions**:

**Secrets:**
- `TS_OAUTH_CLIENT_ID`: OAuth Client ID aus Tailscale
- `TS_OAUTH_SECRET`: OAuth Client Secret aus Tailscale
- `DEPLOY_HOST`: Tailscale-Hostname oder Tailscale-IP des Heimservers (z. B. `homeserver` oder `100.x.y.z`)
- `DEPLOY_USER`: SSH-Benutzer auf dem Heimserver (mit Docker-Berechtigung)
- `DEPLOY_SSH_KEY`: Privater SSH-Key für den Deploy-User (entsprechender Public Key in `~/.ssh/authorized_keys` auf dem Server)
- `DEPLOY_PATH`: Absoluter Pfad zum geklonten Repository auf dem Heimserver (z. B. `/opt/lions-adventskalender`)

**Variables:**
- `DEPLOY_ENABLED`: `true` (auf `false` oder ungesetzt bleibt das Auto-Deploy deaktiviert, z. B. in Forks)
- `COMPOSE_PROFILE` *(optional)*: `funnel` (Option A) oder `cloudflare` (Option B); leer lassen, wenn nur der `app`-Container ohne Tunnel-Sidecar gestartet werden soll.

### Alternative: Self-Hosted GitHub Actions Runner
Falls du keinen Tailscale-OAuth-Tunnel für GitHub Actions einrichten möchtest, kannst du stattdessen einen **Self-Hosted Runner** direkt auf dem Heimserver installieren und den `deploy`-Job auf `runs-on: self-hosted` umstellen.  
> **Sicherheitshinweis:** Self-Hosted Runner sollten **ausschließlich in privaten Repositories** eingesetzt werden, da bei öffentlichen Repositories fremde Pull Requests unter Umständen Code auf dem lokalen Server ausführen könnten.
