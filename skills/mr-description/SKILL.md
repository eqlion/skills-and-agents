---
name: mr-description
description: Drafts concise GitLab MR descriptions that follow the project template and stay under 15 lines. Use when the user asks to create an MR, write/draft an MR description, or open a merge request. Enforces a hard length cap and the repo's Default.md template structure.
---

# MR Description Drafting

Long MR descriptions don't get read. Reviewers skim. Keep the body on one screen and answer three questions: what changed, why, and how to verify.

## Procedure

**Step 1: Gather context**

1. Run `git log <base>..HEAD --oneline` and `git diff <base>...HEAD --stat` to understand the full set of changes on the branch (not just the latest commit).
2. Identify the Jira ticket key from the branch name or recent commit subjects (e.g. `PROJ-1234`).
3. Read `./.gitlab/merge_request_templates/Default.md` — use its headers verbatim.

**Step 2: Draft the title**

Format: `[{jira-task-number}] {change-type-prefix}({optional-change-scope}): {change-type-emoji} {brief-change-description}`

- `{jira-task-number}` — Jira key in `AA-0000` format (e.g. `PROJ-1234`). Derive from branch name or recent commit subjects.
- `{change-type-prefix}`, `{optional-change-scope}`, `{change-type-emoji}`, `{brief-change-description}` — same rules as the `commit` skill (see its type/emoji table and subject constraints: 3–64 chars, imperative mood).

Example: `[PROJ-1234] feat(auth): 🎸 add biometric unlock flow`

**Step 3: Draft the body**

Fill out the template using the rules in the "Rules" section below. Target ≤ 15 lines for the body (excluding title and Jira link).

**Step 4: Create the MR**

Use `glab mr create` with the drafted title and body. See the `glab` skill for command details.

**Flag name:** `glab mr create` uses `--description`, not `--body`. Passing `--body` fails with `Unknown flag: --body`. Use a heredoc to keep formatting:

```bash
glab mr create --title "..." --description "$(cat <<'EOF'
# Links
- TICKET-XXX
...
EOF
)"
```

**Step 5: Verify length**

1. Count the lines of the body that was submitted.
2. If > 20 lines, warn: *"MR description is X lines — consider shortening before requesting reviews."*
3. Offer to regenerate with the strict template.

## Rules

### Hard limits
- **Body**: ≤ 15 lines (excluding the title and Jira link).
- **No file-by-file changelog** — the diff already shows that. Group by area or intent (e.g. "MVI cleanup", "Navigation tests fixed", "Dead code deleted") with a single line each.
- **No "background" or "context" sections longer than 2 sentences**. If background is needed, link to the Jira ticket or design doc.
- **No tables of changes** unless there are >5 distinct logical areas. A bullet list is shorter and just as scannable.

### Required structure

Use the project's GitLab template (`./.gitlab/merge_request_templates/Default.md`) verbatim — same headers, same order, same `/assign me` footer. Do **not** add new top-level sections.

```markdown
# Links
- TICKET-XXX

# What's the goal or problem this MR addresses?
<1–2 sentences. State what's broken/missing and why this MR fixes it. Do NOT restate the ticket — link is enough.>

# How was it implemented?
- <main change 1, one line>
- <main change 2, one line>
- <main change 3, one line>
- <Optional: 1 line for any non-obvious trade-off or design decision>

/assign me
```

### Filling out each section

- **Links**: just the ticket key as a bullet. The hyperlink is added automatically by GitLab's Jira integration. Add additional links (design doc, related MR, incident postmortem) as extra bullets only when they're load-bearing for review.
- **What's the goal**: 1–2 sentences max. The reader has the ticket title in front of them — don't paraphrase it. State the *outcome* this MR delivers, not the steps.
- **How was it implemented**: 3–6 bullets, one line each. Group by area or intent. Skip any bullet whose information is obvious from the diff. If a non-obvious decision needs explaining, add **one** line for it — not a paragraph.
- **`/assign me`**: keep it. It triggers GitLab assignment automation.

### Anti-patterns to avoid
- Restating every section of the plan/requirements doc.
- Listing every modified file with a description.
- Multiple `## What changes` / `### Subsection` levels — flatten to one bullet list.
- Embedding rollback strategy unless rollback is non-trivial.
- "Stats" sections with token counts, file paths, etc.

### When the description can be longer

Exceed the 15-line cap only for:
- Architectural migrations affecting >20 files across modules.
- Breaking API changes with explicit consumer migration steps.
- Security-sensitive changes that need an explicit threat-model rationale.

In all other cases: **15 lines or less**. If you wrote more, delete half and try again.
