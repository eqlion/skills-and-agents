---
name: plan-review
description: Runs the multi-specialist plan review by fanning out to all six plan-review-* sub-agents in parallel and aggregating their findings into an index. Each reviewer reads its prior round (if present), merges in the planner's responses, and writes a fresh file. Use when the user asks to review a plan, stress-test a plan, or run plan review on a task. Do not use for code review (see /ios-review) or for managing task lifecycle (see task-workflow).
---

# /plan-review — Multi-Specialist Plan Review Orchestrator

> **Harness note.** This skill assumes the host harness can spawn parallel sub-agents (it was written against Claude Code's `Agent` tool / `subagent_type` mechanism). On harnesses without parallel sub-agents (Codex, Gemini CLI, etc.), run the six specialists sequentially in fresh contexts instead — each reviewer can read its previous output file and the plan file independently.

This skill orchestrates six domain specialists to review a task's `plan.md`. Each specialist owns one concern (boundaries, contracts, data-flow, requirements-alignment, tradeoffs, testability) and writes its findings to its own per-area file. The per-area file is the single source of truth across rounds — both reviewer findings and planner responses live there.

Plan review is project-agnostic — the same six reviewers run regardless of which project / language the task targets. Project-specific signals (e.g. "Domain → Foundation direction" for iOS, "BFF-as-facade" for BE) are expressed as examples within each agent's checklist rather than as separate agents per project.

## Inputs (required — bail with an error if missing)

- **task_context_path** — absolute path to the task context directory (the folder with `plan.md`, `requirements.md`, etc.). Surface a clear error if not provided. Do not auto-discover.

If the user invokes the skill without supplying `task_context_path`, look for an obvious match (exactly one active task under `./tmp/active/`) and confirm with the user before proceeding. Otherwise ask.

## Procedure

### Step 1 — Validate inputs

1. Confirm `task_context_path` exists and is a directory. If not, error: `task_context_path '<value>' is not a directory`.
2. Confirm `<task_context_path>/plan.md` exists and is non-empty. If missing or empty, write a top-level `<task_context_path>/plan-review/index.md` noting "no plan to review — invoke the `plan` skill first" and exit successfully without spawning reviewers.
3. Note whether `<task_context_path>/requirements.md` exists and is non-empty — the `requirements-alignment` reviewer needs it. If it's missing, the orchestrator still fans out (other reviewers can work without it); `requirements-alignment` will emit a single blocker and stop, per its own contract.

### Step 2 — Prepare output paths

Create the subfolder `<task_context_path>/plan-review/` if it does not exist.

For each specialist, the output path is `<task_context_path>/plan-review/<area>.md` where `<area>` is the agent's tag:

| Sub-agent                            | Area tag                  | Output file                                                       |
| ------------------------------------ | ------------------------- | ----------------------------------------------------------------- |
| `plan-review-boundaries`             | `boundaries`              | `<task_context_path>/plan-review/boundaries.md`                   |
| `plan-review-contracts`              | `contracts`               | `<task_context_path>/plan-review/contracts.md`                    |
| `plan-review-data-flow`              | `data-flow`               | `<task_context_path>/plan-review/data-flow.md`                    |
| `plan-review-requirements-alignment` | `requirements-alignment`  | `<task_context_path>/plan-review/requirements-alignment.md`       |
| `plan-review-tradeoffs`              | `tradeoffs`               | `<task_context_path>/plan-review/tradeoffs.md`                    |
| `plan-review-testability`            | `testability`             | `<task_context_path>/plan-review/testability.md`                  |

Each per-area file is the single source of truth for that area. The reviewer reads the prior version, merges the planner's responses forward, and overwrites — see the **Merging prior findings** rules in [plan-review-output-format.md](../../agents/references/plan-review-output-format.md). Planner responses persist because the reviewer is required to preserve `planner-response` fields verbatim.

Compute the round number for the index by reading the highest `round:` value across the existing per-area files (if any) and adding 1. If no per-area files exist, this is round 1.

### Step 3 — Fan out to all six reviewers in parallel

In a **single message**, issue six Agent tool calls — one per specialist — so they run concurrently. Each call must include:

- `subagent_type`: the sub-agent name from the table above
- `description`: e.g. `"Plan review (boundaries) for <task-id>"`
- `prompt`: a self-contained brief with the exact fields below

Prompt template (substitute the placeholders):

```
You are running a plan review pass.

Inputs:
- task_context_path: <ABSOLUTE_PATH>
- output_path: <ABSOLUTE_OUTPUT_PATH_FOR_THIS_AREA>

Read your agent definition for the in-scope checklist. Read the shared format
at .claude/agents/references/plan-review-output-format.md, including the
Standard Workflow, the Status vocabulary, the Merging prior findings rules,
and the Re-validating accepted wontfixes mechanism (anchor pre-walk before
merge — applies to any prior `resolved` finding that carries
`justification-anchors`).

The artifact under review is <task_context_path>/plan.md. Read it in full.
If your area requires it (requirements-alignment), also read
<task_context_path>/requirements.md in full.

If a prior review file exists at output_path, read it first and merge it
forward per the Merging prior findings rules — preserve every planner-
response verbatim, evaluate fixed/wontfix/disputed claims, set reviewer-
response and the appropriate new status. New findings get status: open.
Drop stale findings (sections no longer present in plan.md) into the
"Dropped from this round" section.

Stay strictly in your lane; everything else goes under "Out of Scope" with a
one-line deferral to the sibling reviewer who owns it. Write the merged file
to output_path (overwriting any prior version).

When done, return ONLY a JSON summary on a single line:

{"area":"<your-area-tag>","status":"ok","counts":{"open":N,"fixed":N,"wontfix":N,"disputed":N,"resolved":N,"withdrawn":N},"by_severity":{"blocker":N,"major":N,"minor":N,"nit":N},"findings_total":N,"new_this_round":N,"dropped":N,"output_path":"<output_path>"}

If you encountered an error you cannot recover from, return:
{"area":"<your-area-tag>","status":"error","error":"<short message>","output_path":"<output_path>"}
```

### Step 4 — Collect results, retry failures

1. Parse the JSON summary returned by each agent.
2. For any reviewer whose `status` is not `ok` (including unparseable returns or missing output files), **retry it** by spawning the same sub-agent again with the same prompt. Up to **two retries** per reviewer (so up to three attempts total).
3. After retries, if any reviewer still has not produced a valid result, do **not** finalize the round. Surface the failure to the user and stop, listing which reviewers failed and the last error message from each.
4. A review round is complete only when all six reviewers have returned `status=ok` and their output file exists on disk.

### Step 5 — Write the aggregated index

Read each `<task_context_path>/plan-review/<area>.md` to enumerate every finding's current status, then write `<task_context_path>/plan-review/index.md` (overwriting any prior index). Format:

```markdown
# Plan Review Index

- **task:** <task-id-or-folder-name>
- **timestamp:** <YYYY-MM-DD HH:MM>
- **round:** <N>

## Convergence

- **converged:** <true | false>   (true iff every finding's status is `resolved` or `withdrawn`)
- **disputed count:** <N>
- **disputed-for-3-rounds count:** <N>

## Status totals

| Status     | Count |
| ---------- | ----- |
| open       | <N>   |
| fixed      | <N>   |
| wontfix    | <N>   |
| disputed   | <N>   |
| resolved   | <N>   |
| withdrawn  | <N>   |
| **all**    | <N>   |

## Severity totals (non-terminal only — open/fixed/wontfix/disputed)

| Severity | Count |
| -------- | ----- |
| blocker  | <N>   |
| major    | <N>   |
| minor    | <N>   |
| nit      | <N>   |

## Per-area Reports

| Area                    | Open | Fixed | Wontfix | Disputed | Resolved | Withdrawn | Report                                              |
| ----------------------- | ---- | ----- | ------- | -------- | -------- | --------- | --------------------------------------------------- |
| boundaries              | <N>  | <N>   | <N>     | <N>      | <N>      | <N>       | [boundaries.md](boundaries.md)                      |
| contracts               | ...  |
| data-flow               | ...  |
| requirements-alignment  | ...  |
| tradeoffs               | ...  |
| testability             | ...  |

## Active worklist

Aggregated list of every finding whose status is **not** terminal (open / fixed / wontfix / disputed), sorted by:
1. Status priority: `disputed` first, then `open`, then `wontfix` (awaiting reviewer), then `fixed` (awaiting reviewer verification)
2. Severity: blocker → major → minor → nit
3. Area

Each row is one line: `<status> · <id> · <severity> · <area> · <short title> · <location>`.

## Disputed details

For each finding in `disputed`, list id, location, both `planner-response` and `reviewer-response`, and consecutive-rounds-disputed.

## Resolved (this round)

Findings that reached terminal status this round. One row per finding: `<status> · <id> · <area> · <short title>`.

## Dropped from scope

Findings each reviewer dropped this round (per "Dropped from this round" in their per-area files), with reason.
```

### Step 6 — Report to the user

Print a short summary (≤ 12 lines):

- Round number
- **Converged: yes/no** — and if no, Active-worklist counts by status
- Status totals row
- One-line note per area with non-terminal findings > 0
- Pointer to `<task_context_path>/plan-review/index.md`
- If any findings are `disputed`, mention the count
- If any reviewer needed retries, mention how many retries were used per area

Do not paste finding contents into the chat — the index file is the source of truth.

## Planner contract

This skill does not edit the plan. After a review round:

1. The planner (user, or an agent driven by the `plan` skill) reads `<task_context_path>/plan-review/index.md`, picks up each item from **Active worklist**, and addresses it by editing `plan.md`.
2. For every `open` or `disputed-by-reviewer` finding, the planner edits the relevant `<task_context_path>/plan-review/<area>.md` directly:
   - Set the finding's `- **status:**` line to `fixed` | `wontfix` | `disputed`.
   - Add or update `- **planner-response:**` with a summary of the plan edit (and the section it landed in) for `fixed`, or a justification (1–4 sentences) for `wontfix` / `disputed`.
   - Do not touch other findings in the file. Do not add new findings.
3. The planner **does not** edit `<task_context_path>/plan-review/index.md` — it gets regenerated on the next `/plan-review` run.
4. After resolutions are recorded, the planner re-runs `/plan-review`. The reviewers will evaluate planner responses and either resolve the findings or hold the line.
5. Repeat until the index reports **converged: yes**. Findings stuck in `disputed` for ≥3 rounds need human escalation.

## Notes

- The skill never mutates source files or `plan.md`. Its writes are: the aggregated `plan-review/index.md` and (transitively, via the spawned sub-agents) the per-area `plan-review/<area>.md` files.
- Specialist definitions live in [.claude/agents/plan-review-*.md](../../agents/). Their shared output schema and merge rules are in [.claude/agents/references/plan-review-output-format.md](../../agents/references/plan-review-output-format.md).
- Stable finding ids are essential for cross-round merges. The id rule lives in the output-format reference; treat any deviation as a bug to fix in the offending agent.
- `plan-review-testability` is experimental — evaluate after a few uses whether the gaps it catches are useful at plan time or better caught at code-review time. If the gaps are mostly redundant with `ios-review-tests`, drop it from the lineup.
