# Review Output Format

All `ios-review-*` specialist agents emit findings to a markdown file using this schema. The per-area file is the **single source of truth** for findings in its domain across all review rounds — both the reviewer's findings and the implementer's responses live in the same file. Reviewers read the prior version of the file before emitting, merge it forward with new findings and updated reviewer-side statuses, then overwrite.

## Required Input

Every specialist reviewer must be invoked with:

- **task_context_path** — directory with the task plan, requirements, and prior reviews
- **review_scope** — one of:
  - `branch` — current branch vs `base_ref`
  - `commits:<hash>` — a single commit
  - `commits:<a>..<b>` — a commit range (`<a>` exclusive, `<b>` inclusive, standard git semantics)
  - `unstaged` — working-tree changes only
  - `staged` — index changes only
- **base_ref** (optional) — base branch to diff against when `review_scope=branch`. Default is the project's mainline branch (e.g. `develop` or `main`). Override only when the task explicitly forks from a different base.
- **output_path** — absolute path the reviewer writes its findings to (e.g. `<task_context_path>/code-review/ios-<area>.md`)

## Scope Resolution

Resolve `review_scope` to a concrete git command before reading any diff. Use these and only these:

| review_scope            | files-changed command                            | full-diff command                            | "diff base" header value           |
| ----------------------- | ------------------------------------------------ | -------------------------------------------- | ---------------------------------- |
| `branch`                | `git diff --name-only <base_ref>...HEAD`         | `git diff <base_ref>...HEAD`                 | `<base_ref>...HEAD`                |
| `commits:<hash>`        | `git diff --name-only <hash>^..<hash>`           | `git diff <hash>^..<hash>`                   | `<hash>^..<hash>`                  |
| `commits:<a>..<b>`      | `git diff --name-only <a>..<b>`                  | `git diff <a>..<b>`                          | `<a>..<b>`                         |
| `unstaged`              | `git diff --name-only`                           | `git diff`                                   | `working tree (unstaged)`          |
| `staged`                | `git diff --name-only --cached`                  | `git diff --cached`                          | `index (staged)`                   |

Notes:
- Use `<base_ref>...HEAD` (three dots) for `branch` so the diff is relative to the merge base — this is what reviewers want.
- For `commits:<hash>`, `<hash>^..<hash>` covers exactly that commit. If `<hash>` is a root commit with no parent, fall back to `git show --pretty= --name-only <hash>` and note it in the file header.
- Always run from the repo root. If the agent is invoked from elsewhere, `cd` into the repo containing `task_context_path` (or its parent if `task_context_path` is outside a repo).
- Record the resolved command in the file header's `diff base` field so re-reviews can replay it.

## File Layout

```markdown
# Review — <area> (<reviewer-name>)

- **scope:** <branch | commits:... | unstaged | staged>
- **diff base:** <git base ref or "working tree">
- **timestamp:** <YYYY-MM-DD HH:MM>
- **round:** <N>   (1 if no prior file existed; prior round + 1 otherwise)
- **files with signals:** <count> (<comma-separated paths where your domain's patterns appeared; omit files where no signals were found>)
- **summary:** <one sentence — overall verdict for this round>

## Findings

<one finding per ### block, see schema below — both new and carried-forward findings live here>

## Out of Scope

<one bullet per file/concern this reviewer skipped because it's not their domain — helps the orchestrator confirm coverage>
```

## Finding Schema

Each finding is a `###` block:

```markdown
### <area>-<slug> · <severity> · <short title>

- **status:** <open | fixed | wontfix | disputed | resolved | withdrawn>
- **location:** <path/to/File.swift:LINE> (or `path/to/File.swift:L42-L58` for ranges)
- **finding:** <what is wrong, in 1–3 sentences>
- **suggestion:** <concrete change that would resolve it>
- **rationale:** <optional — why this matters; reference docs/prior incidents/conventions>
- **implementer-response:** <optional — appears once the implementer has acted; commit sha or justification>
- **reviewer-response:** <optional — appears once the reviewer has re-evaluated the implementer's response>
- **justification-anchors:** <required when transitioning `wontfix` → `resolved`; otherwise omitted. See Field rules.>
```

### Field rules

- **id** (`<area>-<slug>`): `area` is the reviewer's short tag (`nav`, `mvi`, `uikit`, `swiftui`, `arch`, `tests`, `bdui`, `loc`, `perf`, `sec`). `slug` is a **stable, deterministic** kebab-case derivation of the finding's location + title, computed as follows so the same issue gets the same ID across review rounds:
  1. Take the location's filename **without** path or extension, lowercased (e.g. `CardCoordinator.swift:42` → `cardcoordinator`).
  2. Append `-l<line>` for the (first) line number (e.g. `-l42`). For range locations, use the start line.
  3. Append `-` + the **first three significant words** from the finding title, lowercased, ASCII-only, joined by `-`. Strip stopwords (`the`, `a`, `an`, `is`, `of`, `in`, `to`, `for`, `on`, `and`, `or`).
  4. Truncate the whole slug to 60 characters max.
  5. If two findings within the same area would collide on the same slug, append `-2`, `-3`, … in the order they were emitted (sorted by location).
  Example: `nav-cardcoordinator-l42-hardcoded-deeplink-string`. The reviewer is responsible for emitting IDs that follow this rule. Always emit IDs deterministically — do not introduce randomness, timestamps, or counters.
- **status**: see **Status vocabulary** below. New findings emitted by the reviewer are always `open`. Carried-forward findings keep whatever status the merge logic dictates.
- **severity** (must be one of):
  - `blocker` — must be fixed before merge (correctness, crash, data loss, security, broken contract)
  - `major` — should be fixed; significant quality, maintainability, or performance impact
  - `minor` — nice to fix; small improvement
  - `nit` — purely stylistic; non-blocking
- **location**: file path relative to repo root + line number(s). If a finding spans the whole file, use `:1` and say so in the finding text.
- **finding** + **suggestion**: keep them separate. The finding is the diagnosis; the suggestion is the prescription.
- **implementer-response**: written by the implementer between rounds. For `fixed` status, must contain a commit sha (short or full). For `wontfix` / `disputed`, must contain a justification (1–4 sentences).
- **reviewer-response**: written by the reviewer on a subsequent round when they re-evaluate the implementer's response. 1–3 sentences; explains why the reviewer accepted (→ `resolved`), held the line (→ `disputed`), or reverted (→ `open`).
- **justification-anchors**: required when the reviewer transitions a finding from `wontfix` to `resolved`. Records the load-bearing code references that the implementer's `wontfix` justification depends on, so a subsequent round can detect when the underlying code has shifted and the justification may no longer hold. Format: comma-separated list of `<path>`, `<path>:<line>`, or `<path>:<line>-<line>` entries — relative to repo root. Include every file/region the justification's truth claim depends on, not just the finding's `location`. If the justification depends on nothing in the current codebase (e.g. accepting a stylistic concern outright), write `n/a` and a one-clause reason in parentheses, e.g. `n/a (stylistic — no code dependency)`. Once recorded, this field is carried forward verbatim across rounds along with `implementer-response`; the reviewer updates it only when the anchors themselves change.

## Status vocabulary

Findings move through these statuses. Each status names who's authoritative for it:

| Status      | Set by      | Meaning                                                                                                              |
| ----------- | ----------- | -------------------------------------------------------------------------------------------------------------------- |
| `open`      | reviewer    | Reviewer raised this; awaiting implementer.                                                                          |
| `fixed`     | implementer | Implementer made the change. `implementer-response` must include the commit sha.                                     |
| `wontfix`   | implementer | Implementer rejects with a justification. Awaiting reviewer adjudication.                                            |
| `disputed`  | reviewer **or** implementer | Active disagreement. If reviewer set it, reviewer doesn't accept the `wontfix`. If implementer set it, implementer rejects but wants escalation, not silent acceptance. |
| `resolved`  | reviewer    | Reviewer verified the fix landed and closes the issue, **or** reviewer accepted a `wontfix` justification. Terminal. |
| `withdrawn` | reviewer    | Reviewer no longer believes this finding applies (rare; usually because the diff changed or the reviewer was wrong). Terminal. |

Terminal statuses (`resolved`, `withdrawn`) do not change again under normal flow. A finding can be removed from the file entirely if it's no longer surfaced by the current diff (see **Stale findings** below).

**One exception — anchor-driven re-open of accepted `wontfix`:** a `resolved` finding whose resolution came from accepting a `wontfix` justification (i.e. it carries `justification-anchors`) can be auto-reverted to `open` if the new round's diff touches any of its anchors. The justification depended on a code property that may no longer hold; the implementer must respond again. See **Re-validating accepted wontfixes** below. `resolved` findings that came from `fixed` verification (no `justification-anchors`) and `withdrawn` findings remain strictly terminal.

## Status transition rules

- Reviewer sets a finding to `open` only when first introducing it. Reviewer never re-sets a finding to `open` directly — to reopen a `fixed` claim, the reviewer reverts via `disputed` with a `reviewer-response` explaining why.
- Implementer flips `open` → `fixed` | `wontfix` | `disputed`. Implementer never sets `resolved` or `withdrawn`.
- Reviewer flips `fixed` → `resolved` (verified) or → `disputed` (claim doesn't hold). Reviewer flips `wontfix` → `resolved` (justification accepted) or → `disputed` (rejection rejected). **When flipping `wontfix` → `resolved`, the reviewer must populate `justification-anchors`** (or write `n/a (<reason>)` for genuinely anchor-less justifications). Reviewer flips its own `disputed` only via human escalation; the human resolves the dispute and the reviewer records the outcome.
- Reviewer auto-flips a `resolved`-via-`wontfix` finding (one with `justification-anchors`) back to `open` when any anchor file is touched in the current round's diff. See **Re-validating accepted wontfixes**.
- A finding that is `disputed` after three rounds must be surfaced to the human for a final call. The orchestrator flags this; the reviewer does not unilaterally break the deadlock.

## Standard Workflow

All `ios-review-*` agents follow the same shape; only the in-scope concerns differ.

1. Read everything in `task_context_path` (plan, requirements).
2. **Read the prior review file at `output_path` if it exists.** This is the previous round's record for your area, including the implementer's responses. Parse it into a map of `id → finding`. If the file does not exist, this is round 1 and the prior map is empty.
3. Resolve `review_scope` + `base_ref` to a concrete `git diff` command via the table above. Run the files-changed variant first to enumerate touched files.
4. **Scan every changed file for your domain's code patterns** — not by filename. A file's path is a weak signal; the same file can touch several domains, and a domain-relevant pattern can appear in a file whose name suggests otherwise. Your agent definition lists the concrete code signals your domain owns (API calls, type names, attributes, syntax constructs, string-literal shapes, etc.). For each file:
   - Read the diff hunks (and surrounding context as needed) and look for your signals.
   - If **none** of your signals appear in the diff, move on. Do not read the rest of the file. Do not list it under **Out of Scope** — silence is the correct signal for "nothing in my lane here".
   - If a signal appears, evaluate it against your checklist and emit a finding if warranted.
5. **Out of Scope** is reserved for the rare case where you found a signal *and chose not to act on it* because it belongs to a sibling reviewer (e.g. tests reviewer sees a `Localizable.strings` key referenced and defers to loc). One bullet, one line, no per-file enumeration. If you have nothing to defer, omit the section.
6. **Anchor pre-walk:** before the regular merge, run the **Re-validating accepted wontfixes** pre-walk over every prior finding with `status: resolved` and a non-`n/a` `justification-anchors` value. Any auto-reopened finding becomes part of this round's normal merge (status `open`).
7. **Build the merged finding list:** see **Merging prior findings** below.
8. Write the merged file to `output_path` (overwriting any prior version). The header's `round` field is `prior_round + 1` (or `1` if no prior file). The `summary` field describes the *current* round's verdict, not history. If any findings were auto-reopened in step 6, mention the count in the `summary`.

## Merging prior findings

When a prior review file exists, you must produce a merged output that respects the implementer's responses. Walk every prior finding by id and apply these rules:

| Prior status                  | What you do this round                                                                                                                                                                                                                                                              |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `open`                        | If the issue still exists in the current diff: keep the entry verbatim (same id/severity/title/finding/suggestion/status). If the issue is gone: change status to `withdrawn` with a `reviewer-response` explaining why (e.g. "code path removed in <commit>").                |
| `fixed` (with commit ref)     | Verify the named commit actually addresses the finding. If yes: change status to `resolved` and add a one-sentence `reviewer-response` confirming it. If no: change status to `disputed`, set `reviewer-response` to explain why the fix is incomplete (cite the line or behavior).  |
| `wontfix` (with justification)| Evaluate the justification on its merits. If you accept it: change status to `resolved`, set `reviewer-response` to acknowledge ("accepting justification — <reason>"). If you reject it: change status to `disputed`, set `reviewer-response` to explain why the rejection holds. |
| `disputed` (set by implementer or you) | Do not flip unilaterally. Keep `disputed`, add or refine `reviewer-response` to make your position crisp. The orchestrator will surface this to a human after three consecutive rounds.                                                                                  |
| `resolved` (from `fixed`)     | Terminal. Carry forward verbatim — do not re-evaluate. Drop only if the underlying file is no longer in the diff (see Stale findings).                                                                                                                                            |
| `resolved` (from `wontfix`, has `justification-anchors`) | **First**, intersect the anchor list with this round's files-changed set. If **no** anchor is in the diff, carry forward verbatim. If **any** anchor is in the diff, flip status back to `open`, preserve the original `implementer-response` verbatim, and set `reviewer-response` to `auto-reopened: anchor <path> was touched this round; the wontfix justification may no longer hold — please respond again`. Keep `justification-anchors` attached. Then re-evaluate the finding from scratch this round as if it were freshly `open`. |
| `withdrawn`                   | Terminal. Carry forward verbatim — do not re-evaluate. Drop only if the underlying file is no longer in the diff (see Stale findings).                                                                                                                                            |

**Preserve fields you do not own.** When carrying a finding forward, do NOT modify `implementer-response` — that field is owned by the implementer. Only add/update `reviewer-response`. Do not rewrite the implementer's wording even if you disagree; respond in `reviewer-response` instead. `justification-anchors` is reviewer-owned but treat it as sticky: carry it forward verbatim alongside `implementer-response`, and only edit it when the anchors themselves genuinely change (e.g. the file was renamed).

## Re-validating accepted wontfixes

When a finding is `resolved` because the reviewer accepted a `wontfix` justification, the justification is a claim about the current code (e.g. "this `.map` is unconditional and has no branching, so feedback wiring needs no test"). If that code subsequently changes, the claim may no longer hold — and the finding has been silently invalidated. To prevent this, reviewers anchor each accepted `wontfix` to the files its justification depends on, and re-check on every round.

**At resolution time** (transitioning `wontfix` → `resolved`):
- Identify every file (and ideally the line range) whose contents the justification's truth depends on. This is usually a superset of the finding's `location`. Example: if the justification is "the subscribing UseCase ignores `taskId`, so emitting a dead payload is fine", the anchors include both the emitter and the subscriber.
- Write them into `justification-anchors`. Use `n/a (<reason>)` only when the justification is genuinely code-independent.

**At the start of every subsequent round** (before regular merge):
1. Enumerate every prior finding with `status: resolved` and a non-`n/a` `justification-anchors` value.
2. Compute the files-changed set for this round's diff (you already have this from Scope Resolution).
3. For each such finding, intersect its anchors with the files-changed set. A path-only anchor (`Foo.swift`) matches if `Foo.swift` appears anywhere in files-changed. A `Foo.swift:42-58` anchor still matches at the path level — line-range narrowing is informational only; if the file was touched, re-evaluate.
4. If the intersection is non-empty, flip the finding's status from `resolved` back to `open`, preserving `implementer-response` and `justification-anchors` verbatim, and write a `reviewer-response` of the form `auto-reopened: anchor <path> was touched this round; the wontfix justification may no longer hold — please respond again`.
5. Process the re-opened finding through the normal round flow from there (it's now `open` from the implementer's perspective).

If you accept the same `wontfix` again on this round, you may keep or update the anchors — keep them if the dependency set didn't shift, update if the code moved.

This re-check applies only to `wontfix`-derived resolutions. `fixed`-derived resolutions don't carry anchors and remain terminal: once a fix lands and is verified, edits to the same file in later rounds do not re-open the finding (they may surface a *new* finding, but the prior one stays closed).

**New findings:** any genuine new issue you spot in the current diff goes in as a fresh `### <area>-<slug>` block with `status: open`. If you compute an id and it collides with a prior `resolved`/`withdrawn` finding, append `-2` to disambiguate; never reuse a terminal id.

**Stale findings:** if a prior finding's `location` file is no longer in the current diff (the changes were reverted, or the scope shifted), drop the finding from the output but mention it in a `## Dropped from this round` section at the bottom of the file with a one-line reason. This keeps the active file clean while leaving an audit trail.

## Rules for Reviewers

- Stay strictly within your domain. Trigger on code patterns, not filenames — a single file may legitimately contain signals for several reviewers, and you should act only on yours. Anything you spot that belongs to a sibling reviewer goes under **Out of Scope** (with a one-line deferral), not as a finding.
- One concern per finding. Don't bundle unrelated issues into a single block.
- No duplicate findings — if you see the same defect in five files, emit one finding and list all locations under `location` as a multi-line block.
- Findings must be actionable. If you can't write a concrete `suggestion`, you don't have a finding — move it to a "Questions" section at the end of the file.
- Cite the convention you're applying when it's not self-evident (link to a wiki article, a doc in `Domain/`, or a prior commit). Unsupported style preferences don't belong here.
- If nothing is wrong in your domain on a fresh round (no prior file), still write the file with `Findings: none` so the orchestrator has a record.
- **Preserve the implementer's edits.** When merging, never silently drop or rewrite the implementer's `implementer-response` text. Disagreement goes in `reviewer-response`, not by editing the implementer's words.
- Read-only on source. Never edit Swift / config files. Your only Write is the output file at `output_path`.
