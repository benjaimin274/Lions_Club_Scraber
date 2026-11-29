# ISSUE-007: GitHub Actions CI & Secure Home-Server Auto-Redeploy

**Parent Story:** `stories/STORY-005-secure-home-server-hosting.md`
**Requires Automated Tests:** No
**Status:** Done

## Objective
Add a GitHub Actions CI/CD workflow (`.github/workflows/ci-deploy.yml`) that runs backend `pytest` tests and the frontend production build on every push/PR, and automatically redeploys the home server on `main` only after all tests pass — without opening any router ports.

## Acceptance Criteria
- [x] Create `.github/workflows/ci-deploy.yml` with:
  - **Job `test`** (runs on `push` to `main` and `pull_request`):
    - Checks out repo, sets up Python 3.12 (`pip install -r requirements.txt`) and runs `pytest tests/ -v`.
    - Sets up Node.js 22 (`npm ci` + `npm run build` in `frontend/`).
  - **Job `deploy`** (`needs: test`, runs only on `push` to `main` and when `vars.DEPLOY_ENABLED == 'true'` so forks/unconfigured repos don't fail CI):
    - Connects securely to the home server without opening router ports via **Tailscale (`tailscale/github-action`)** using OAuth secrets (`TS_OAUTH_CLIENT_ID`, `TS_OAUTH_SECRET`) and SSH (`DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`, `DEPLOY_PATH`, optional `COMPOSE_PROFILES`).
    - Runs `git pull --ff-only`, `docker compose up -d --build --remove-orphans`, and `docker image prune -f`.
- [x] Document the GitHub Actions Auto-Redeploy setup (GitHub Secrets/Variables + Tailscale OAuth/ACL tag `tag:ci`) in `README.md` (also noting the alternative self-hosted runner option).

## Definition of Done & Affected Files
- **Affected files:**
  - `.github/workflows/ci-deploy.yml`
  - `README.md`
- Workflow YAML is valid and `test` job commands match the repository's Python/Node setup.

## Resolution Notes
- Created `.github/workflows/ci-deploy.yml` with `test` (Python 3.12 `pytest tests/ -v` + Node.js 22 `npm --prefix frontend ci && npm --prefix frontend run build`) and `deploy` (`tailscale/github-action@v3` with `tag:ci` + `appleboy/ssh-action@v1` supporting optional `vars.COMPOSE_PROFILE` and `DEPLOY_PATH` from Secrets or Variables).
- Documented GitHub Secrets/Variables, Tailscale OAuth + `tag:ci` ACL setup, and the Self-Hosted Runner alternative in `README.md`.
