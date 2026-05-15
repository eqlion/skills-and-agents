---
description: Extract reusable insights from this session into the wiki
---

Analyse the current session and capture insights worth saving to `./wiki/` so future agents can skip re-exploring the same ground.

**What counts as worth saving:**
- Results of code deep-dives that took non-trivial time (architecture maps, call chains, module boundaries, data flow) — even if derivable from code, storing the result saves the next agent 15+ minutes.
- Non-obvious gotchas, edge cases, flaky test patterns, build quirks.
- Conventions, decisions, or flows discovered during the task that aren't documented elsewhere.
- Useful code references (`path:line`) for key pivot points.

**Reject:**
- Task-specific state or in-flight decisions.
- Anything already in your project memory file (AGENTS.md / CLAUDE.md / equivalent) or an existing wiki article (unless updating).

**Procedure:**
1. Scan the session for insights matching the criteria above.
2. For each: check `./wiki/index.md` and the relevant project index. If an article covers the topic, plan an UPDATE (refresh content, bump `last_verified` to today). Otherwise plan a CREATE under the correct project folder, or at the wiki root if cross-cutting.
3. Write directly — no confirmation step. Wiki is agent-only.
4. Every CREATE/UPDATE must:
   - Use the frontmatter format from project memory file (`title`, `description`, `project` or `cross-cutting`, `last_verified`).
   - Append one line to `./wiki/log.md` (append-only, never overwrite).
   - Update the relevant `index.md` with a one-line entry.
5. If you create a new project folder, add it to the root `./wiki/index.md`.
6. Report a brief summary of files created/updated at the end.
