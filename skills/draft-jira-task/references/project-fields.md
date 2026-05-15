# Project-specific Jira fields

Cloud: `<your-jira-site>.atlassian.net` (cloudId `<your-cloud-id>`).

## Global custom field IDs (shared across all projects on your Jira site)

Custom field IDs are specific to each Jira Cloud instance — look up the IDs for your site (e.g. via `/rest/api/3/field` or the field admin UI) and substitute them below.

| Field | Custom field ID | Type | Notes |
|---|---|---|---|
| Story points | `<your-project's-story-points-field>` | integer | `{"<story-points-field>": 0}` |
| Sprint | `<your-project's-sprint-field>` | sprint id (integer) | Set via `editJiraIssue` after creation, not in `createJiraIssue`. JQL: `sprint in openSprints()`. Read `<sprint-field>[0].id` from any issue currently in the active sprint. |

## Example project-specific fields

Some projects add their own custom fields (e.g. a mobile platform multi-select). Document them here per project.

| Field | Custom field ID | Type | Allowed values | Notes |
|---|---|---|---|---|
| Mobile Platform | `<your-project's-platform-field>` | multi-select | `iOS`, `Android` | MUST be array: `[{"value": "iOS"}]`. Single object returns `Specify the value for Mobile Platform in an array`. |

## Title automation

Some Jira projects have automation rules that prepend a platform emoji (e.g. 🍏 for iOS) to issue titles after creation. The `createJiraIssue` response will reflect the original title; subsequent reads will show the emoji-prefixed version. Mention this once to the user when it happens; do not attempt to strip the emoji.

## Branch / commit conventions

Not part of issue creation, but useful when the user asks for a branch name after creation:

- Branch: `<type>/PROJ-XXXX` (no trailing slug). `<type>` is conventional-commit type (`feat`, `fix`, `chore`, `refactor`, etc.).
- See the repo memory file (`AGENTS.md` / `CLAUDE.md`) for MR title format per project.
