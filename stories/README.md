# Stories (`stories/`)

High-level user stories and feature epics live here (e.g. `STORY-001-<slug>.md`).

## Workflow
1. Add or select a high-level story in `stories/`.
2. Run the **`story-refiner`** subagent on that story to break it down into smaller, granular, test-flagged implementation chunks in `issues/` (`issues/ISSUE-XXX-<short-title>.md`).
3. Run **`test-writer`** (for `Requires Automated Tests: Yes` issues) and **`feature-coder`** on each issue in `issues/`.
