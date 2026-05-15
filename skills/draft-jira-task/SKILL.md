---
name: draft-jira-task
description: Drafts a Jira ticket as a markdown preview for user review, iterates on feedback, then creates the issue in Jira via the Atlassian MCP. Use when the user asks to draft a Jira task, write a Jira ticket, create a backlog item with proper scope, or prepare a ticket before opening it. Handles project-specific custom fields (story points, mobile platform, sprint), parent linking, and self-assignment. Do not use for editing existing issues, transitioning issues, creating subtasks under an Epic without review, or bulk ticket creation from a spec (see atlassian:spec-to-backlog).
---

# Draft Jira Task

A two-phase workflow: **draft → review → create**. Never call `createJiraIssue` before the user has approved the draft.

## Procedures

**Step 1: Gather inputs**
1. Confirm with the user (only when ambiguous): project key, issue type, parent (Epic or parent task), assignee, story points, sprint inclusion.
2. If a file or code excerpt is the subject of the ticket, read it first — the description must cite concrete file paths, line counts, and existing symbols rather than speculation.
3. If the user says "assign to me" or omits assignee, plan to call `mcp__plugin_atlassian_atlassian__atlassianUserInfo` later — do not ask for an email.

**Step 2: Draft the ticket as markdown**
1. Read `assets/ticket-template.md` and produce the draft inline in the chat (do not write to disk).
2. Title: human-readable, no commit-style prefix, no leading emoji (project automation may prepend one — warn the user once after creation if it happens).
3. Body sections, in order: Description, Goal, Scope, Out of scope, Acceptance criteria, Testing. Omit a section only if explicitly irrelevant.
4. Surface a metadata header above the body listing: Type, Project, Parent, Mobile Platform (if applicable), Story points, Assignee. The user reviews these as part of the draft.
5. End the draft with a short prompt: "Look good? Once you confirm, I will create it in Jira." Do not proceed until the user says yes (or asks for edits).

**Step 3: Apply review feedback**
1. Treat every user reply between draft and confirmation as a revision request. Re-emit the full updated draft, not a diff.
2. If the user changes scope significantly, re-check Step 1 inputs (e.g., story points may shift).

**Step 4: Resolve IDs before creation**
1. Get the cloud ID via `mcp__plugin_atlassian_atlassian__getAccessibleAtlassianResources` (cache it for the rest of the session).
2. If assignee is the current user, call `mcp__plugin_atlassian_atlassian__atlassianUserInfo` and use its `account_id`. Email lookup via `lookupJiraAccountId` can be unreliable on some Jira Cloud sites — prefer `atlassianUserInfo` for self-assignment.
3. If sprint inclusion is requested, find the active sprint ID by running JQL `project = <KEY> AND sprint in openSprints()` via `searchJiraIssuesUsingJql` with `fields: ["<your-project's-sprint-field>"]`, then read the sprint `id` from the first issue's `<sprint-field>[0].id`.
4. For project-specific custom field IDs, read `references/project-fields.md`.

**Step 5: Create the issue**
1. Call `mcp__plugin_atlassian_atlassian__createJiraIssue` with `contentFormat: "markdown"` and the full ticket body as `description`.
2. Pass custom fields via `additional_fields`. Multi-select fields (e.g. Mobile Platform) MUST be wrapped in an array: `[{"value": "iOS"}]` — single objects produce a `Specify the value for X in an array` error.
3. Story points are numeric: `{"<your-project's-story-points-field>": 0}` (not a string, not an object).
4. Do not include sprint in `additional_fields` at creation. Add it in Step 6 via a separate edit — sprint assignment during creation is unreliable.

**Step 6: Add to sprint (optional)**
1. If sprint inclusion was requested, call `mcp__plugin_atlassian_atlassian__editJiraIssue` with `fields: {"<your-project's-sprint-field>": <sprintId>}` (integer, not array).

**Step 7: Report back**
1. Reply with the issue key as a clickable link: `[PROJ-XXXX](https://<your-jira-site>.atlassian.net/browse/PROJ-XXXX)` and a one-line confirmation of what was set (parent, SP, sprint).
2. If the returned title differs from what was sent (e.g. an emoji was prepended by automation), note it once and offer no further action unless the user objects.

## Error Handling

* `Specify the value for X in an array` → re-send the field as `[{"value": "..."}]`.
* `lookupJiraAccountId` returns zero users for a known email → fall back to `atlassianUserInfo` if the assignee is the current user, otherwise ask the user for the display name and re-query.
* `createJiraIssue` succeeds but parent is missing in the response → the parent key was invalid or the issue type does not support that parent; re-check with `getJiraIssue` on the parent.
* User asks for sprint inclusion but `openSprints()` returns nothing → the board has no active sprint; ask the user whether to skip or pick a future sprint by name.
* If the user has not yet confirmed the draft and asks to "create it anyway", confirm once explicitly before calling `createJiraIssue` — the review gate exists to prevent half-baked tickets.
