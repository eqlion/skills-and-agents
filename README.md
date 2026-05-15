# Agent Config — Public Bundle

A curated bundle of role prompts, workflows, skills, and hooks for AI coding harnesses (Claude Code, Codex, Gemini CLI, Cursor, Aider, etc.). Extracted from my personal setup and scrubbed for public sharing.

Most of this is geared around iOS development (MVI architecture, Coordinator navigation, Tuist modular projects), with a smaller set of cross-cutting tools for planning, reviewing, and writing skills. The files are written as plain markdown with [Anthropic-style skill frontmatter](https://github.com/anthropics/skills) so they port cleanly between harnesses — though a few orchestrator skills rely on parallel sub-agent spawning that today only Claude Code offers natively.

## Layout

```
agents/              Role prompts — specialists for code review and plan review
agents/references/   Shared format/checklist files referenced by agents
commands/            Workflow prompts (/implement, /retrospect, /update-wiki, /ship-it)
skills/              Skills (commit, plan, requirements, plan-review, task-workflow, ios-*, etc.)
hooks/               Shell hooks — Claude Code's hook input format (see Install)
```

"Agent", "command", and "skill" are Claude Code's terms. Other harnesses call the same units different things — see the [Install](#install) section for the mapping.

## Install

### Claude Code

Drop the contents into either `~/.claude/` (global) or `<repo>/.claude/` (per-project):

```bash
# Global install
cp -R agents commands skills hooks ~/.claude/

# Or per-project
cp -R agents commands skills hooks /path/to/repo/.claude/
```

Hooks need to be wired through `settings.json` — see [the Claude Code hooks docs](https://docs.claude.com/en/docs/claude-code/hooks).

### Codex CLI

Codex doesn't auto-load arbitrary folders, but it does honor `AGENTS.md`. Two options:

1. **Reference from `AGENTS.md`.** Add a "Working procedures" section in `~/.codex/AGENTS.md` (or your project's `AGENTS.md`) that points Codex at the files it should pull in:
   ```markdown
   ## Working procedures
   When the user asks for a plan, read ./agent-config/skills/plan/SKILL.md and follow it.
   When the user asks to draft requirements, read ./agent-config/skills/requirements/SKILL.md.
   When the user asks to commit, read ./agent-config/skills/commit/SKILL.md.
   …
   ```
   Then check this repo out under your project as `./agent-config/`.
2. **Inline the ones you want.** Copy the body of the skill(s) you care about straight into your `AGENTS.md`. Drop the YAML frontmatter — Codex doesn't use it.

The orchestrator skills (`ios-review`, `plan-review`) fan out to multiple specialists. Codex has no parallel sub-agent primitive, so run each specialist as its own prompt (one Codex invocation per specialist, or sequential within one session).

### Gemini CLI

Gemini CLI reads `GEMINI.md` for per-project instructions. Same pattern as Codex: either reference these files from `GEMINI.md`, or paste the bodies of the skills you want directly into it.

### Cursor / Continue / Aider

Cursor reads `.cursor/rules/`. Continue reads `.continue/rules/`. Aider reads `CONVENTIONS.md`. The frontmatter `description` lines in each skill file are good source material for one-line rule entries; the file bodies are good source material for longer procedure rules.

### Generic / no harness support

Treat the bundle as a prompt library. When you want to run a workflow, paste the relevant skill body into your assistant of choice along with your task.

## What's in here

### Specialists (`agents/`)
- **`ios-review-*`** — A ten-specialist panel for iOS code review (architecture, MVI, navigation, SwiftUI, UIKit, tests, BDUI, localisation, performance, security). Each owns one cross-cutting concern. Driven by the `ios-review` skill.
- **`plan-review-*`** — A six-specialist panel for reviewing plan documents (boundaries, contracts, data flow, requirements alignment, testability, tradeoffs). Driven by the `plan-review` skill.

### Workflows (`commands/`)
- **`/implement`** — execute a task plan end-to-end with tests, commits, and review.
- **`/retrospect`** — write a session retrospective into the active task folder.
- **`/update-wiki`** — extract reusable knowledge from a session into a per-project wiki.
- **`/ship-it`** — wrap a task: MR description → push → open MR → move Jira → retrospect → archive.

### Skills (`skills/`)
- **`task-workflow`** — lightweight draft/active/archived task lifecycle in a gitignored folder.
- **`plan`** / **`requirements`** — drafts a task's technical (HOW) vs product (WHAT) spec.
- **`plan-review`** / **`ios-review`** — fan-out orchestrators that drive the review panels. Need parallel sub-agent spawning to be efficient — degrade gracefully to sequential.
- **`commit`** — git-cz-based commits with diff analysis and logical splitting.
- **`mr-description`** — short, template-compliant GitLab MR descriptions.
- **`draft-jira-task`** — preview-then-create Jira tickets via an Atlassian MCP server.
- **`ios-project-commands`** / **`ios-running-tests`** — iOS build/test wrappers around `xcodebuild`.
- **`localisation-extraction`** — extracts user-facing strings into a Localizable.strings flow.
- **`skill`** — authors new skills following the agentskills.io spec.
- **`xcodebuildmcp-cli`** — quick reference for the xcodebuildmcp CLI.

### Hooks (`hooks/`)
- **`wiki-reminder.sh`** — nudges the agent to check `./wiki/` before exploring code.
- **`wiki-extract.sh`** — extracts insights from a session into the wiki.

**These hooks are Claude-Code-specific** — they consume Claude Code's hook input JSON (`tool_input.subagent_type`, transcript paths). Other harnesses don't have an equivalent input contract; you'd need to port them.

## Conventions assumed

These pieces lean on a few project conventions you'll see references to. They're not required, but the workflow is most coherent when they're in place:

- A `./wiki/` folder per repo for agent-maintained, append-only project knowledge (with an `index.md` per area and a global `log.md`).
- A `./tmp/<task-id>/` folder per active task containing `requirements.md`, `plan.md`, `code-review/`, etc.
- A project memory file (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or equivalent) capturing durable rules.
- Conventional-commit branch naming (`feat/PROJ-1234`, `fix/PROJ-1234`).
- Jira for tickets, GitLab for MRs (commands are easy to adapt to GitHub).

Most paths and identifiers in the files have been genericized — search for `your-ios-app`, `your-bff`, `PROJ-XXXX`, `<your-jira-site>`, etc.

## License

MIT — do whatever you want with it.
