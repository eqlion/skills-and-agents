# Plan Review Output Format

All `plan-review-*` specialist agents emit findings to a markdown file using this schema. The per-area file is the **single source of truth** for findings in its domain across all review rounds — both the reviewer's findings and the planner's responses live in the same file. Reviewers read the prior version of the file before emitting, merge it forward with new findings and updated reviewer-side statuses, then overwrite.

Plan review operates on the **plan document** (`plan.md` in the task folder), not a git diff. It does not reference code unless the plan explicitly does. Some reviewers also read `requirements.md` — only those that need to (e.g. `plan-review-requirements-alignment`).

## Required Input

Every specialist reviewer must be invoked with:

- **task_context_path** — absolute path to the task folder. The reviewer reads `<task_context_path>/plan.md` (and `<task_context_path>/requirements.md` when applicable) and writes to `<output_path>`.
- **output_path** — absolute path the reviewer writes its findings to (e.g. `<task_context_path>/plan-review/<area>.md`)

There is no `review_scope` for plan review — the input is always the current `plan.md` in full. There is no `base_ref` — plan iteration is round-based, not commit-based.

## File Layout

```markdown
# Plan Review — <area> (<reviewer-name>)

- **task:** <task-id-or-folder-name>
- **timestamp:** <YYYY-MM-DD HH:MM>
- **round:** <N>   (1 if no prior file existed; prior round + 1 otherwise)
- **summary:** <one sentence — overall verdict for this round>

## Findings

<one finding per ### block, see schema below — both new and carried-forward findings live here>

## Out of Scope

<one bullet per concern this reviewer noticed but is deferring to a sibling reviewer (e.g. boundaries reviewer sees a testability gap and defers to testability). Omit the section if you have nothing to defer.>
```

## Finding Schema

Each finding is a `###` block:

```markdown
### <area>-<slug> · <severity> · <short title>

- **status:** <open | fixed | wontfix | disputed | resolved | withdrawn>
- **location:** <section path inside plan.md, e.g. "Design decisions → Sync vs async boundary">
- **finding:** <what is wrong or missing, in 1–4 sentences>
- **suggestion:** <concrete change that would resolve it — a specific edit to plan.md, not a code change>
- **rationale:** <optional — why this matters; reference convention, wiki, prior incident>
- **planner-response:** <optional — appears once the planner has acted; either a one-sentence summary of the plan edit (with the section it landed in) or a justification for `wontfix` / `disputed`>
- **reviewer-response:** <optional — appears once the reviewer has re-evaluated the planner's response>
- **justification-anchors:** <required when transitioning `wontfix` → `resolved`; otherwise omitted. See Field rules.>
```

### Field rules

- **id** (`<area>-<slug>`): `area` is the reviewer's short tag (`boundaries`, `contracts`, `data-flow`, `requirements-alignment`, `tradeoffs`, `testability`). `slug` is a **stable, deterministic** kebab-case derivation of the finding's location + title, computed as follows so the same issue gets the same ID across review rounds:
  1. Take the deepest section name in **location**, lowercased, non-alphanumerics replaced with `-` (e.g. "Design decisions → Sync vs async boundary" → `sync-vs-async-boundary`).
  2. Append `-` + the **first three significant words** from the finding title, lowercased, ASCII-only, joined by `-`. Strip stopwords (`the`, `a`, `an`, `is`, `of`, `in`, `to`, `for`, `on`, `and`, `or`).
  3. Truncate the whole slug to 60 characters max.
  4. If two findings within the same area would collide on the same slug, append `-2`, `-3`, … in the order they were emitted.
  Example: `tradeoffs-sync-vs-async-boundary-alternative-dismissed-too-fast`. Always emit IDs deterministically — no randomness, timestamps, or counters.
- **status**: see **Status vocabulary** below. New findings emitted by the reviewer are always `open`. Carried-forward findings keep whatever status the merge logic dictates.
- **severity** (must be one of):
  - `blocker` — must be resolved before implementation begins (the plan is wrong or missing something load-bearing)
  - `major` — should be resolved; significant gap or wrong design choice
  - `minor` — nice to clarify; small improvement
  - `nit` — purely stylistic; non-blocking
- **location**: section path inside `plan.md`, written so a reader can `Ctrl-F` for it. Use `→` to nest (e.g. `Architecture overview → Module / layer breakdown → Domain.UserChallenges`). If the gap is *absence* of content, write `<missing>` followed by where it should go (e.g. `<missing> Design decisions → Error handling strategy`).
- **finding** + **suggestion**: keep them separate. The finding is the diagnosis; the suggestion is the prescription — and the prescription is always an edit to `plan.md`, never a code change.
- **planner-response**: written by the planner (user or agent revising the plan) between rounds. For `fixed` status, briefly note what was added/changed and which section it landed in. For `wontfix` / `disputed`, contain a justification (1–4 sentences).
- **reviewer-response**: written by the reviewer on a subsequent round when they re-evaluate the planner's response. 1–3 sentences; explains why the reviewer accepted (→ `resolved`), held the line (→ `disputed`), or reverted (→ `open`).
- **justification-anchors**: required when the reviewer transitions a finding from `wontfix` to `resolved`. Records the load-bearing plan sections that the planner's `wontfix` justification depends on, so a subsequent round can detect when the underlying plan has shifted and the justification may no longer hold. Format: comma-separated list of section paths (same format as `location`, using `→` for nesting). Include every section the justification's truth claim depends on, not just the finding's `location`. If the justification depends on nothing in the current plan (e.g. accepting an out-of-scope concern outright), write `n/a` and a one-clause reason in parentheses, e.g. `n/a (out-of-scope by design)`. Once recorded, this field is carried forward verbatim across rounds along with `planner-response`; the reviewer updates it only when the anchor sections themselves are renamed or restructured.

## Status vocabulary

Identical to code review. Findings move through these statuses; each names who's authoritative for it:

| Status      | Set by    | Meaning                                                                                                              |
| ----------- | --------- | -------------------------------------------------------------------------------------------------------------------- |
| `open`      | reviewer  | Reviewer raised this; awaiting planner.                                                                              |
| `fixed`     | planner   | Planner made the change. `planner-response` summarises the edit and names the section it landed in.                  |
| `wontfix`   | planner   | Planner rejects with a justification. Awaiting reviewer adjudication.                                                |
| `disputed`  | reviewer or planner | Active disagreement. If reviewer set it, reviewer doesn't accept the `wontfix`. If planner set it, planner rejects but wants escalation. |
| `resolved`  | reviewer  | Reviewer verified the plan edit landed and addresses the concern, **or** reviewer accepted a `wontfix` justification. Terminal. |
| `withdrawn` | reviewer  | Reviewer no longer believes this finding applies (rare). Terminal.                                                   |

Terminal statuses (`resolved`, `withdrawn`) do not change again under normal flow.

**One exception — anchor-driven re-open of accepted `wontfix`:** a `resolved` finding whose resolution came from accepting a `wontfix` justification (i.e. it carries `justification-anchors`) can be reverted to `open` if any of its anchor sections in the current `plan.md` have changed in a way that affects the justification. The justification depended on a plan property that may no longer hold; the planner must respond again. See **Re-validating accepted wontfixes** below. `resolved` findings that came from `fixed` verification (no `justification-anchors`) and `withdrawn` findings remain strictly terminal.

## Status transition rules

- Reviewer sets `open` only when first introducing a finding. To reopen a `fixed` claim, the reviewer reverts via `disputed` with a `reviewer-response` explaining why.
- Planner flips `open` → `fixed` | `wontfix` | `disputed`. Planner never sets `resolved` or `withdrawn`.
- Reviewer flips `fixed` → `resolved` (verified) or → `disputed` (claim doesn't hold). Reviewer flips `wontfix` → `resolved` (justification accepted) or → `disputed`. **When flipping `wontfix` → `resolved`, the reviewer must populate `justification-anchors`** (or write `n/a (<reason>)` for genuinely anchor-less justifications).
- Reviewer reverts a `resolved`-via-`wontfix` finding (one with `justification-anchors`) back to `open` when re-reading the anchor sections reveals the justification no longer holds. See **Re-validating accepted wontfixes**.
- A finding that is `disputed` after three rounds must be surfaced to the human for a final call.

## Standard Workflow

All `plan-review-*` agents follow the same shape; only the in-scope concerns differ.

1. Read `<task_context_path>/plan.md` in full. If your area requires it (e.g. requirements-alignment), also read `<task_context_path>/requirements.md`. If `plan.md` is missing or empty, write a single `### <area>-no-plan · blocker · plan.md missing or empty` finding and stop.
2. **Read the prior review file at `output_path` if it exists.** Parse it into a map of `id → finding`. If the file does not exist, this is round 1.
3. Walk the plan looking for issues in **your** domain checklist. The plan is short — read every section, not just the ones whose title matches your lane. A misplaced contract decision can hide inside "Architecture overview" rather than "Design decisions".
4. Anything outside your domain that you spot → list under **Out of Scope** with a one-line deferral to the sibling reviewer who owns it. Don't emit findings outside your lane.
5. **Anchor pre-walk:** before the regular merge, run the **Re-validating accepted wontfixes** pre-walk over every prior finding with `status: resolved` and a non-`n/a` `justification-anchors` value. Any finding whose justification no longer holds becomes part of this round's normal merge (status `open`).
6. **Build the merged finding list:** see **Merging prior findings** below.
7. Write the merged file to `output_path` (overwriting any prior version). Round is `prior_round + 1` (or `1` if no prior file). The `summary` field describes the *current* round's verdict, not history. If any findings were auto-reopened in step 5, mention the count in the `summary`.

## Merging prior findings

When a prior review file exists, produce a merged output that respects the planner's responses. Walk every prior finding by id and apply:

| Prior status                  | What you do this round                                                                                                                                                                                                                                                              |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `open`                        | If the gap still exists in the current `plan.md`: keep the entry verbatim. If the plan now addresses it: change status to `withdrawn` with a `reviewer-response` explaining why (e.g. "addressed in new section X without explicit response").                                  |
| `fixed`                       | Verify the planner's claimed edit actually addresses the finding. If yes: change status to `resolved` and add a one-sentence `reviewer-response`. If no: change status to `disputed`, set `reviewer-response` to explain why the fix is incomplete (cite the section/text).      |
| `wontfix`                     | Evaluate the justification on its merits. If you accept it: change status to `resolved`, set `reviewer-response` to acknowledge. If you reject it: change status to `disputed`, set `reviewer-response` to explain why the rejection holds.                                       |
| `disputed`                    | Do not flip unilaterally. Keep `disputed`, add or refine `reviewer-response`. Escalate after 3 rounds.                                                                                                                                                                            |
| `resolved` (from `fixed`)     | Terminal. Carry forward verbatim — do not re-evaluate. Drop only if the related plan section was wholly removed (see Stale findings).                                                                                                                                             |
| `resolved` (from `wontfix`, has `justification-anchors`) | **First**, re-read each anchor section in the current `plan.md` and judge whether the planner's original justification still holds against what the section now says. If yes, carry forward verbatim. If no, flip status back to `open`, preserve the original `planner-response` verbatim, and set `reviewer-response` to `auto-reopened: anchor section <path> changed; the wontfix justification no longer holds because <one-sentence reason citing the section text> — please respond again`. Keep `justification-anchors` attached. Then re-evaluate the finding from scratch this round as if it were freshly `open`. |
| `withdrawn`                   | Terminal. Carry forward verbatim. Drop only if the related plan section was wholly removed (see Stale findings).                                                                                                                                                                  |

**Preserve fields you do not own.** Do NOT modify `planner-response`. Only add/update `reviewer-response`. `justification-anchors` is reviewer-owned but treat it as sticky: carry it forward verbatim alongside `planner-response`, and only edit it when the anchor sections themselves are renamed or restructured.

## Re-validating accepted wontfixes

When a finding is `resolved` because the reviewer accepted a `wontfix` justification, the justification is a claim about what the plan currently says (e.g. "the plan already commits to a single sync boundary in the data layer, so no second async hop is needed here"). If the plan subsequently changes, the claim may no longer hold — and the finding has been silently invalidated. To prevent this, reviewers anchor each accepted `wontfix` to the plan sections its justification depends on, and re-check on every round.

**At resolution time** (transitioning `wontfix` → `resolved`):
- Identify every section whose contents the justification's truth depends on. This is usually a superset of the finding's `location`. Example: if the justification rests on a commitment made in "Architecture overview → Module layering", that section is an anchor — even if the finding itself lives under "Design decisions".
- Write them into `justification-anchors`. Use `n/a (<reason>)` only when the justification is genuinely plan-independent.

**At the start of every subsequent round** (before regular merge):
1. Enumerate every prior finding with `status: resolved` and a non-`n/a` `justification-anchors` value.
2. For each such finding, re-read the anchor sections in the current `plan.md`. Compare what they now say against what the original `planner-response` justification asserted about them.
3. If the justification still holds, carry the finding forward verbatim.
4. If any anchor section's substance has shifted enough to invalidate the justification, flip the finding's status from `resolved` back to `open`, preserving `planner-response` and `justification-anchors` verbatim, and write a `reviewer-response` of the form `auto-reopened: anchor section <path> changed; <one-sentence reason> — please respond again`.
5. Process the re-opened finding through the normal round flow from there (it's now `open` from the planner's perspective).

If you accept the same `wontfix` again on this round, you may keep or update the anchors — keep them if the dependency set didn't shift, update if the relevant sections moved or were renamed.

This re-check applies only to `wontfix`-derived resolutions. `fixed`-derived resolutions don't carry anchors and remain terminal: once a plan edit lands and is verified, later edits to the same section do not re-open the finding (they may surface a *new* finding, but the prior one stays closed).

**New findings:** any genuine new gap in the current plan goes in as a fresh `### <area>-<slug>` block with `status: open`. If a computed id collides with a prior `resolved`/`withdrawn` finding, append `-2`.

**Stale findings:** if a prior finding's section is no longer present in `plan.md` (the section was deleted entirely), drop the finding from the output but mention it in `## Dropped from this round` with a one-line reason.

## Rules for Reviewers

- Stay strictly within your domain. A plan can contain signals for several reviewers in a single sentence — act only on yours. Sibling concerns go under **Out of Scope** with a one-line deferral.
- Findings must be actionable. The suggestion must be an editable change to `plan.md`. If you can't write one, move it to a "Questions" section at the end of the file.
- Don't critique the plan's writing quality. Vague prose is only a finding if the vagueness hides a real design gap in your lane.
- Don't ask the plan to enumerate implementation details — those are deliberately out of scope per the `plan` skill's drafting rules. A plan that doesn't list file paths is a *good* plan, not a gap.
- Cite the convention you're applying when it's not self-evident (link to a wiki article, a codebase doc, a prior plan). Unsupported style preferences don't belong here.
- If nothing is wrong in your domain on a fresh round, still write the file with `Findings: none` so the orchestrator has a record.
- **Preserve the planner's edits.** Never silently drop or rewrite a `planner-response`. Disagreement goes in `reviewer-response`.
- Read-only on `plan.md` and `requirements.md`. Your only Write is the output file at `output_path`.
