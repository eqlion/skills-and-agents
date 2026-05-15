---
description: Execute a task plan end-to-end with tests, commits, and review
argument-hint: <task-id>
---

/task-workflow activate $ARGUMENTS

Read both `requirements.md` (the product spec — WHAT and WHY) and `plan.md` (the technical spec — architecture, layering, design decisions) in the active task folder. The plan describes the shape of the change at the architectural level; it deliberately does **not** enumerate every file to touch or include code snippets. Derive the concrete file edits yourself from the architecture, the existing codebase, and the acceptance criteria. If the plan doesn't say where a specific responsibility lives, that's a deliberate gap for you to resolve — do not skip a needed change just because no file path appears in the plan.

Work in logical units (one cohesive change at a time) rather than predefined phases. For each unit: (1) make all edits the unit requires, (2) run the affected tests and capture output to a log file, (3) if tests or build fail, grep the log for errors, fix them, and re-run up to 5 times, (4) only move to the next unit when the current one builds and its tests pass, (5) `/commit` each unit separately with a descriptive message. If you encounter an architectural decision the plan didn't anticipate, make the call that's consistent with the plan's stated decisions and tradeoffs, note it in the task folder's `progress.md`, and keep going.

At the end, run the project's code-review skill (e.g. `/ios-review` for iOS projects) and address any findings. Do not stop or ask questions unless you hit an unrecoverable blocker — log decisions to `progress.md` and keep going.
