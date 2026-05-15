---
name: ios-review
description: Runs the multi-specialist iOS code review by fanning out to all ten ios-review-* sub-agents in parallel and aggregating their findings into an index file. Each reviewer reads its prior round (if present), merges in the implementer's responses, and writes a fresh file. Use when the user asks to review a branch, a commit, a commit range, staged changes, or unstaged changes in the your-ios-app project. Do not use for non-iOS repos or when the user wants a single-domain review.
---

# /ios-review — Multi-Specialist iOS Review Orchestrator

> **Harness note.** This skill assumes the host harness can spawn parallel sub-agents (it was written against Claude Code's `Agent` tool / `subagent_type` mechanism). On harnesses without parallel sub-agents (Codex, Gemini CLI, etc.), run the ten specialists sequentially in fresh contexts instead — each reviewer reads its previous output file and the diff independently.

This skill orchestrates ten domain specialists to review changes in your iOS app repo. Each specialist owns one area (navigation, MVI, UIKit, SwiftUI, architecture, tests, BDUI, localisation, performance, security) and writes its findings to its own per-area file. The per-area file is the single source of truth across rounds — both reviewer findings and implementer responses live there.

## Inputs (required — bail with an error if either is missing)

- **task_context_path** — absolute path to the task context directory (the folder with `plan.md`, `requirements.md`, etc.). Surface a clear error if not provided. Do not auto-discover.
- **review_scope** — one of:
  - `branch`
  - `commits:<hash>`
  - `commits:<a>..<b>`
  - `unstaged`
  - `staged`

## Optional inputs

- **base_ref** — overrides the default base branch (e.g. `develop` or `main`). Only relevant when `review_scope=branch`.
- **areas** — restricts the fan-out to a subset of area tags (comma-separated, from the table below: `nav,mvi,uikit,swiftui,arch,tests,bdui,loc,perf,sec`). When set, only the listed reviewers run; the others are **carried forward unchanged** from the prior round. Use when the prior round resolved everything except findings in one or two areas and the implementer's fix is scoped to those areas. Omit (or pass `all`) to run the full ten-agent fan-out — this is the default and required whenever the diff itself has changed materially.

If the user invokes the skill without supplying both required inputs, ask once for them and stop. Do not infer.

### When `areas` is safe to use

Selective re-run is a token-saving optimisation, not a default. Only set `areas` when **all** of the following hold:

- A full round has already completed on this `task_context_path` (per-area files exist).
- The implementer's response to the prior round touched code that the *un-selected* reviewers would have nothing to say about (e.g. test-only changes when re-running just `tests`; an MVI-internal refactor when re-running just `mvi`).
- No new files were added to the diff that an un-selected reviewer owns (e.g. don't skip `loc` if `.strings` files just appeared).

When in doubt, run the full fan-out. The cost of a stale "still resolved" finding is higher than the cost of re-running ten agents.

## Procedure

### Step 1 — Validate inputs

1. Confirm `task_context_path` exists and is a directory. If not, error: `task_context_path '<value>' is not a directory`.
2. Confirm `review_scope` matches one of the five forms. If not, error with the list of accepted forms.
3. If `review_scope=branch`, set `base_ref` to the user-provided value or default to `develop`.
4. Resolve the concrete `git diff` invocation per the **Scope Resolution** table in [review-output-format.md](../../agents/references/review-output-format.md). Run the files-changed variant once to confirm the diff is non-empty. If empty: write a top-level `<task_context_path>/code-review/index.md` noting "no changes in scope" and exit successfully without spawning reviewers.

### Step 2 — Prepare output paths

Create the subfolder `<task_context_path>/code-review/` if it does not exist. iOS reviewer outputs are prefixed `ios-` so other-language reviewers (BE, FE) can co-exist in the same folder in the future without name collisions.

For each specialist, the output path is `<task_context_path>/code-review/ios-<area>.md` where `<area>` is the agent's tag:

| Sub-agent                  | Area tag | Output file                                             |
| -------------------------- | -------- | ------------------------------------------------------- |
| `ios-review-navigation`    | `nav`    | `<task_context_path>/code-review/ios-nav.md`            |
| `ios-review-mvi`           | `mvi`    | `<task_context_path>/code-review/ios-mvi.md`            |
| `ios-review-uikit`         | `uikit`  | `<task_context_path>/code-review/ios-uikit.md`          |
| `ios-review-swiftui`       | `swiftui`| `<task_context_path>/code-review/ios-swiftui.md`        |
| `ios-review-architecture`  | `arch`   | `<task_context_path>/code-review/ios-arch.md`           |
| `ios-review-tests`         | `tests`  | `<task_context_path>/code-review/ios-tests.md`          |
| `ios-review-bdui`          | `bdui`   | `<task_context_path>/code-review/ios-bdui.md`           |
| `ios-review-localisation`  | `loc`    | `<task_context_path>/code-review/ios-loc.md`            |
| `ios-review-performance`   | `perf`   | `<task_context_path>/code-review/ios-perf.md`           |
| `ios-review-security`      | `sec`    | `<task_context_path>/code-review/ios-sec.md`            |

Each per-area file is the single source of truth for that area. The reviewer reads the prior version, merges the implementer's responses forward, and overwrites — see the **Merging prior findings** rules in [review-output-format.md](../../agents/references/review-output-format.md). Implementer responses persist because the reviewer is required to preserve `implementer-response` fields verbatim.

Compute the round number for the index by reading the highest `round:` value across the existing per-area files (if any) and adding 1. If no per-area files exist, this is round 1.

### Step 3 — Fan out to reviewers in parallel

Determine the active reviewer set:

- If `areas` is unset, empty, or `all` → all ten reviewers.
- Otherwise → only the reviewers whose area tag is in the `areas` list. Bail with an error if any tag is unknown.

For every area **not** in the active set, the corresponding `<task_context_path>/code-review/ios-<area>.md` is left untouched on disk (the prior round's contents are carried forward verbatim). The index in Step 5 still enumerates those files so their findings appear in totals and worklist. If `areas` is set but a non-selected area has no prior file (round 1 did not run, or it's stale), bail and ask the user to run a full round first.

In a **single message**, issue one Agent tool call per active reviewer so they run concurrently. Each call must include:

- `subagent_type`: the sub-agent name from the table above
- `description`: e.g. `"Navigation review of <scope>"`
- `prompt`: a self-contained brief with the exact fields below

Prompt template (substitute the placeholders):

```
You are running a review pass for the iOS project.

Inputs:
- task_context_path: <ABSOLUTE_PATH>
- review_scope: <SCOPE_AS_PROVIDED>
- base_ref: <BASE_REF_OR_NA>
- output_path: <ABSOLUTE_OUTPUT_PATH_FOR_THIS_AREA>

Read your agent definition for the in-scope checklist. Read the shared format
at .claude/agents/references/review-output-format.md, including the Scope
Resolution table, the Standard Workflow, the Status vocabulary, the Merging
prior findings rules, and the Re-validating accepted wontfixes mechanism
(anchor pre-walk before merge — applies to any prior `resolved` finding that
carries `justification-anchors`).

If a prior review file exists at output_path, read it first and merge it
forward per the Merging prior findings rules — preserve every implementer-
response verbatim, evaluate fixed/wontfix/disputed claims, set reviewer-
response and the appropriate new status. New findings get status: open.
Drop stale findings (location files no longer in the diff) into the
"Dropped from this round" section.

Run git from the iOS repo root. Review every
changed file. Stay strictly in your lane; everything else goes under "Out of
Scope". Write the merged file to output_path (overwriting any prior version).

When done, return ONLY a JSON summary on a single line:

{"area":"<your-area-tag>","status":"ok","counts":{"open":N,"fixed":N,"wontfix":N,"disputed":N,"resolved":N,"withdrawn":N},"by_severity":{"blocker":N,"major":N,"minor":N,"nit":N},"findings_total":N,"new_this_round":N,"dropped":N,"output_path":"<output_path>"}

If you encountered an error you cannot recover from, return:
{"area":"<your-area-tag>","status":"error","error":"<short message>","output_path":"<output_path>"}
```

Pass the iOS repo root explicitly in the prompt so each reviewer runs git from there.

### Step 4 — Collect results, retry failures

1. Parse the JSON summary returned by each agent.
2. For any reviewer whose `status` is not `ok` (including unparseable returns or missing output files), **retry it** by spawning the same sub-agent again with the same prompt. Up to **two retries** per reviewer (so up to three attempts total).
3. After retries, if any reviewer still has not produced a valid result, do **not** finalize the round. Surface the failure to the user and stop, listing which reviewers failed and the last error message from each. The user decides whether to retry manually or skip.
4. A review round is only considered complete when **every reviewer in the active set** has returned `status=ok` and their output file exists on disk. Un-selected reviewers (when `areas` was used) are not part of the active set — their prior files satisfy the completeness check.

### Step 5 — Write the aggregated index

Read each `<task_context_path>/code-review/ios-<area>.md` to enumerate every finding's current status, then write `<task_context_path>/code-review/index.md` (overwriting any prior index). Format:

```markdown
# Review Index

- **scope:** <review_scope>
- **diff base:** <resolved diff base, e.g. develop...HEAD>
- **timestamp:** <YYYY-MM-DD HH:MM>
- **round:** <N>
- **areas re-run this round:** <all | comma-separated list>   (when not `all`, the un-listed area files were carried forward from round N-1)

## Convergence

- **converged:** <true | false>   (true iff every finding's status is `resolved` or `withdrawn` — both terminal)
- **disputed count:** <N>
- **disputed-for-3-rounds count:** <N>   (findings whose status has been `disputed` in three consecutive rounds — these need human escalation)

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

| Area          | Open | Fixed | Wontfix | Disputed | Resolved | Withdrawn | Report                            |
| ------------- | ---- | ----- | ------- | -------- | -------- | --------- | --------------------------------- |
| navigation    | <N>  | <N>   | <N>     | <N>      | <N>      | <N>       | [ios-nav.md](ios-nav.md)          |
| mvi           | ...  |
| ...           | ...  |

## Active worklist

Aggregated list of every finding whose status is **not** terminal (open / fixed / wontfix / disputed), sorted by:
1. Status priority: `disputed` first (needs attention), then `open`, then `wontfix` (awaiting reviewer), then `fixed` (awaiting reviewer verification)
2. Severity: blocker → major → minor → nit
3. Area

Each row is one line: `<status> · <id> · <severity> · <area> · <short title> · <location>`.

This is the implementer's and reviewer's joint worklist:
- `open` and `disputed` (set-by-reviewer) → implementer acts next
- `fixed` and `wontfix` → reviewer acts next on the next round
- `disputed` (set-by-implementer) → human escalation if it has been disputed for 3 rounds

## Disputed details

For each finding currently in `disputed` status, list the id, location, both
`implementer-response` and `reviewer-response` text, and the count of
consecutive rounds it has been disputed. Findings disputed for ≥3 consecutive
rounds are flagged for human resolution.

## Resolved (this round)

Findings that reached terminal status (`resolved` or `withdrawn`) **this round**. One row per finding: `<status> · <id> · <area> · <short title>`. This is the audit trail for the current round.

## Dropped from scope

Findings each reviewer dropped this round (per the "Dropped from this round" section in their per-area files), along with the reviewer's reason. May be empty.
```

To compute the per-status and per-severity counts, parse each `<task_context_path>/code-review/ios-<area>.md` and read the `- **status:**` line of each finding. To compute "disputed-for-3-rounds": this requires comparing against prior round indices, which we don't currently retain. For now, leave this as a TODO — the orchestrator can implement it later by stashing each round's index as `<task_context_path>/code-review/round-<N>.md` before overwriting. Until then, count any `disputed` finding once and surface to the user that the 3-round detection is not yet wired up.

### Step 6 — Report to the user

Print a short summary (≤ 12 lines):

- Round number and scope (note "selective: <areas>" when `areas` was used)
- **Converged: yes/no** — and if no, the count of Active worklist items broken down by status (open / fixed / wontfix / disputed)
- Status totals row
- One-line note per area with non-terminal findings > 0
- Pointer to `<task_context_path>/code-review/index.md`
- If any findings are `disputed`, mention the count and that the index has details
- If any reviewer needed retries, mention how many retries were used per area

Do not paste finding contents into the chat — the index file is the source of truth.

## Implementer contract

This skill does not fix findings. After a review round:

1. The implementer (main agent, sub-agent, or human) reads `<task_context_path>/code-review/index.md`, picks up each item from **Active worklist**, and addresses it.
2. For every `open` or `disputed-by-reviewer` finding, the implementer edits the relevant `<task_context_path>/code-review/ios-<area>.md` directly:
   - Set the finding's `- **status:**` line to `fixed` | `wontfix` | `disputed`.
   - Add or update the `- **implementer-response:**` line with a commit sha (for `fixed`) or justification (1–4 sentences for `wontfix` / `disputed`).
   - Do not touch other findings in the file. Do not add new findings.
3. The implementer **does not** edit `<task_context_path>/code-review/index.md` — it gets regenerated on the next `/ios-review` run.
4. After resolutions are recorded, the implementer re-runs `/ios-review` with the same `task_context_path` and `review_scope`. The reviewers will read the prior per-area files, evaluate the implementer's responses, and either resolve the findings (`fixed`→`resolved`, `wontfix`→`resolved`) or hold the line (`disputed`).
5. Repeat until the index reports **converged: yes**. Findings stuck in `disputed` for ≥3 rounds need human escalation.

## Notes

- The skill never mutates source files. Its writes are: the aggregated `<task_context_path>/code-review/index.md` and (transitively, via the spawned sub-agents) the per-area `<task_context_path>/code-review/ios-<area>.md` files.
- Specialist definitions live in [.claude/agents/ios-review-*.md](../../agents/). Their shared output schema and merge rules are in [.claude/agents/references/review-output-format.md](../../agents/references/review-output-format.md).
- Stable finding ids are essential for cross-round merges. If a reviewer emits non-deterministic ids (counters, timestamps, randomness), every round will look like all-new findings and merging breaks. The id rule lives in the output-format reference; treat any deviation as a bug to fix in the offending agent.
- The reviewer is responsible for preserving `implementer-response` fields verbatim during the merge. If we observe drift in practice (the reviewer rewriting the implementer's text), the orchestrator can be hardened with a post-flight check that diffs the prior file against the new file and flags any unexplained changes to implementer-response fields.
