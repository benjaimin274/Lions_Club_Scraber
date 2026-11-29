# Bare `pytest` CLI Fails with `ModuleNotFoundError: No module named 'backend'` in CI

## Symptom
Running bare `pytest tests/ -v` (such as in GitHub Actions `.github/workflows/ci-deploy.yml`) failed during collection on `tests/test_scraper.py` with `ModuleNotFoundError: No module named 'backend'`, while `python -m pytest tests/ -v` passed locally.

## Root Cause
1. Invoking the `pytest` console script directly does not add the current working directory to `sys.path`, whereas `python -m pytest` does.
2. `tests/test_scraper.py` imports `from backend.config import load_settings` at module top level, and the repository had no `pyproject.toml` / `pytest.ini` configuring `pythonpath = ["."]`.

## Fix
1. Added `pyproject.toml` with `[tool.pytest.ini_options]` setting `pythonpath = ["."]` so both bare `pytest` and `python -m pytest` resolve `backend`.
2. Updated `.github/workflows/ci-deploy.yml` to run `python -m pytest tests/ -v` for defense-in-depth.

## Prevention Rule
Always configure `pythonpath = ["."]` in `pyproject.toml` when tests import local top-level packages without an editable package install, and verify CI changes with bare `pytest` as well as `python -m pytest`.
