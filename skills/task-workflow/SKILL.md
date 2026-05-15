---
name: task-workflow
description: Manages a lightweight task lifecycle with draft/active/archived stages inside a local gitignored folder. Use when the user asks to create a task, start work on a task, archive a task, or check task status. Also use when the user says "new task", "start task", "archive task", or references the tmp task folder. Do not use for git operations, CI/CD, or Jira-only actions.
---

# Task Workflow

Manages task folders through three lifecycle stages: **draft** -> **active** -> **archived**.

Task folders live under `./tmp/` in the project root and are always gitignored.

## Arguments

The skill accepts: `<subcommand> [task-id]`

| Subcommand | Arguments | Description |
|---|---|---|
| `init` | none | Scaffold the `./tmp/` directory structure |
| `create` | `<task-id>` | Create a new task in draft |
| `activate` | `<task-id>` | Move a task from draft to active |
| `archive` | `<task-id>` | Move a task from active to archived |
| `status` | none | List tasks in each stage |

If no subcommand is given, show the table above and ask what the user wants to do.

If `task-id` is not provided for `create`/`activate`/`archive`, list existing tasks in the relevant stage and ask the user to pick one (or provide a new ID for `create`).

For `create`, fetch the Jira task's title via the Atlassian MCP (`mcp__plugin_atlassian_atlassian__getJiraIssue`) — do not ask the user for it and do not invent one. If the fetch fails, surface the error and stop; ask the user to supply the title only as a fallback.

## Task folder naming

Task folders are named `<task-id>-<slug>`, where `<slug>` is derived from the Jira task title:

1. Lowercase the title.
2. Replace any run of non-alphanumeric characters with a single hyphen.
3. Trim leading/trailing hyphens.
4. Truncate to 50 characters, then trim any trailing hyphen.

Example: task `PROJ-1000` with title "Refactoring shop coordinator" → folder `PROJ-1000-refactoring-shop-coordinator`.

When resolving a task by `<task-id>` for `activate`/`archive`, match folders whose name equals `<task-id>` or begins with `<task-id>-`. If multiple folders match, list them and ask the user to pick. If none match, list the stage's tasks and ask.

## Subcommand: `init`

1. Create directories: `./tmp/draft/`, `./tmp/active/`, `./tmp/archived/`.
2. If inside a git repo, append `tmp/` to `.git/info/exclude` (if not already present) — this excludes the folder from git locally without modifying any tracked files. If not a git repo, skip this step.
3. Copy the workflow description into `./tmp/`: read `references/workflow.md` from this skill directory and write it to `./tmp/workflow.md`.
4. Report completion.

## Subcommand: `create <task-id>`

1. If `./tmp/` does not exist, run the `init` subcommand first.
2. Fetch the Jira issue's title via `mcp__plugin_atlassian_atlassian__getJiraIssue` using `<task-id>` as the issue key. If the call fails, surface the error and ask the user to supply the title as a fallback.
3. Compute `<slug>` from the fetched title using the rules in "Task folder naming" above.
4. Create the empty folder `./tmp/draft/<task-id>-<slug>/`. Do not populate it with files — this skill owns lifecycle only, not content.
5. Report: task created in draft. Point the user at the `requirements` skill (to draft `requirements.md` — the product spec) and the `plan` skill (to draft `plan.md` — the technical spec) as the natural next steps when they're ready.

## Subcommand: `activate <task-id>`

1. Resolve the draft folder: look for `./tmp/draft/<task-id>/` or `./tmp/draft/<task-id>-*/`. If none, list draft tasks and ask the user to pick. If multiple, list them and ask.
2. Move the folder from `./tmp/draft/<folder>/` to `./tmp/active/<folder>/`, preserving the name.
3. Attempt to transition the corresponding Jira ticket to **In Progress**. If the transition isn't available (missing ticket ID, no permissions, transition not offered by the workflow, etc.), highlight the issue to the user and continue — don't block the activation.
4. Report: task is now active, and whether the Jira transition succeeded.

Branch creation is not part of `activate`; the plan's "Initial steps" drive that so plans that start from a stacked base or target a non-default upstream can express it explicitly.

## Subcommand: `archive <task-id>`

1. Resolve the active folder: look for `./tmp/active/<task-id>/` or `./tmp/active/<task-id>-*/`. If none, list active tasks and ask the user to pick. If multiple, list them and ask.
2. Move the folder from `./tmp/active/<folder>/` to `./tmp/archived/<folder>/`, preserving the name.
3. Attempt to transition the corresponding Jira ticket to **Review**. If the transition isn't available, highlight the issue to the user and continue.
4. Report: task archived, and whether the Jira transition succeeded.

## Subcommand: `status`

1. List the contents of `./tmp/draft/`, `./tmp/active/`, and `./tmp/archived/` (folder names only, skip hidden files).
2. Display as a simple table grouped by stage.

## Related skills (content lives elsewhere)

This skill manages lifecycle only. The content that fills a task folder is owned by other skills:

- **`requirements`** skill — drafts and refines `requirements.md` (product spec).
- **`plan`** skill — drafts and refines `plan.md` (technical spec).
- **`/implement`** command — executes the plan, creates progress logs, handles commits and review.
- **`/ship-it`** command — wraps up an implemented task (MR, retrospective, archive).

If a user asks task-workflow to write requirements, draft a plan, or describe what a plan should contain, redirect them to the relevant skill above. This skill should not embed templates or prescribe content shapes for those documents.
