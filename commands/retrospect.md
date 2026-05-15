---
description: Write a retrospective on this session into the task folder
---

Write a retrospective on the task worked on in this session to `retrospection.md` inside that task's folder.

**Find the task folder:**
- Look in the current session context for the task that was implemented (active or archived — either is fine).
- If you cannot locate it from context, ask the user for the path. Do not guess.

**Ground every claim in the session:**
Each observation must cite a specific moment (tool call, file edit, decision point). Avoid vibes-based commentary.

**Structure (use these exact sections):**

```markdown
# Retrospective — {task name} — {YYYY-MM-DD}

## What worked
Concrete moments where a tool, skill, prompt, or approach saved time or avoided a mistake.

## What went poorly
Symptoms AND root causes. If something took many turns or required rework, say why.

## Time sinks
Specific steps that consumed disproportionate turns/tokens. Quantify when possible.

## Proposed improvements
Categorise each item:
- **Tool / skill gaps** — missing capability, or existing tool used wrong
- **Prompt / context fixes** — what the agent should be told up front next time
- **Wiki / doc gaps** — knowledge that would have helped; run `/update-wiki` if applicable
- **Project-memory rules** — durable rules worth adding, with proposed wording

## Actionable follow-ups
Concrete changes: file path + what to change. Not vague ideas.
```

**Output rules:**
- If `retrospection.md` already exists, append a new dated section rather than overwriting.
- If the retro surfaces reusable code-exploration insights, flag that `/update-wiki` should also be run.
- If it surfaces a durable rule, draft the exact memory-file line.
