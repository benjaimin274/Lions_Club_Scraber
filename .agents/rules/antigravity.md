# Antigravity Rules — Lions Club Adventskalender

Project-specific rules for Antigravity in this repository (**Lions Club Horb-Sulz Adventskalender**: FastAPI backend + `requests`/`BeautifulSoup`/`pandas` scraper + `.env` config, and React/Vite/TypeScript/Tailwind CSS Christmas-themed frontend).

- **Hard Boundary:** Never act outside the repository folder (no file access, installs, or commands outside it). Scratch files go inside the repo, never into external temp folders.
- **Shell & Python:** Run PowerShell commands with `run_command`. Run Python **only** through the repository virtualenv (`.\.venv\Scripts\python.exe <script or -m module>`). Never run bare `python`, `python -`, or inline-Python heredocs (they can hang waiting for stdin).
- **Testing & Verification:**
  - Backend tests live in `tests/` and run via `.\.venv\Scripts\python.exe -m pytest tests/ -v`.
  - Frontend build/typecheck runs via `npm --prefix frontend run build`.
- **Configuration & Secrets:** Ticket numbers (`TICKET_NUMBERS`), `ADVENT_YEAR`, `BASE_TAG_URL`, and `STOP_URL` are configured in `.env` (never commit `.env`; keep `.env.example` up to date).
- **Worktrees:** If using git worktrees, place them in `.agents/worktrees/<task-slug>` (git-ignored). Search inside worktrees with `git -C <worktree> grep -n <pattern>` and `Get-ChildItem`.
- **Stories & Issues Workflow:** High-level features/epics live in `stories/` (`STORY-XXX-<slug>.md`). The `story-refiner` subagent breaks a story from `stories/` into smaller, granular, test-flagged implementation chunks in `issues/` (`ISSUE-XXX-<slug>.md`), which are then handled by `test-writer` (if `Requires Automated Tests: Yes`) and `feature-coder`.
- **Subagents:** The personas `story-refiner`, `test-writer`, and `feature-coder` are defined in `.agents/agents/` and invoked with `invoke_subagent` by name. Do not re-create them with `define_subagent`. Agent files are read at session start: after adding or renaming one, start a new session.
- **Manual UI Checks:** Use the browser subagent against `http://localhost:5173` (with FastAPI running on `http://localhost:8000`) when verifying the Christmas frontend.
- **Git & Atomic Commits:** Commit completed, verified changes autonomously using clear, small **atomic commits** (one logical issue/concern per commit, e.g. `feat(issue-XXX): ...`, `docs(...): ...`, `ci(...): ...`). Never commit `.env` or secrets.
