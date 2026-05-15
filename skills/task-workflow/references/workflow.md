# Task Workflow

Tasks move through three stages, each represented by a directory under `./tmp/`.

## Stages

### 1. Draft (`./tmp/draft/<task-id>/`)

Research and planning phase. A task folder is created here when work begins on scoping. Typical contents over time: a product spec (`requirements.md`), codebase investigation notes (`findings.md`), POC / ADR notes, and a technical plan (`plan.md`). The shapes of those documents are owned by separate skills (`requirements`, `plan`); this workflow skill does not prescribe their content.

A task stays in draft until the supporting documents are filled in to the user's satisfaction and implementation is ready to begin.

### 2. Active (`./tmp/active/<task-id>/`)

Implementation phase. The task folder is moved here when coding starts.

Additional files that may appear during this stage:
- `progress.md` — running notes from the implementation (decisions, deviations, blockers)
- `review.md` and per-area `review-*.md` — output from code review
- `mr-description.md` — merge/pull request description draft

### 3. Archived (`./tmp/archived/<task-id>/`)

Completed work. The task folder is moved here after the merge/pull request is created and the ticket is moved to review. Serves as a historical reference for past decisions and approaches; commonly also contains `retrospection.md` written during wrap-up.

## Folder naming

Use the ticket ID when available (e.g., `PROJ-2618-brief-title`). For tasks without a ticket, use a short descriptive slug (e.g., `provisioning-migration-cleanup`).

## Lifecycle summary

```
draft/  ──(start work)──>  active/  ──(MR/PR created)──>  archived/
```
