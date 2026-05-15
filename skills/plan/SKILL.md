---
name: plan
description: Drafts or refines a task's technical specification (plan.md) — HOW we'll achieve the goal at the architectural level. Covers modules and layers involved, where responsibility lives, design decisions and their tradeoffs. Use when the user asks to draft, refine, or stress-test a plan, design the solution, or work through architecture for a task. Do not use for product requirements (see the `requirements` skill), for managing task lifecycle (see `task-workflow`), or for executing the implementation (see `/implement`).
---

# Plan (technical spec)

`plan.md` is the **technical spec** for a task. It answers HOW we're going to achieve the goal stated in `requirements.md` — at the architectural level: which modules and layers are involved, where new responsibility lives, what flows through where, what alternatives were considered, and why this shape was chosen.

A good plan is one a senior engineer could read and then go implement the feature themselves without needing to ask which files to open — because the architecture and boundaries are clear enough to make those decisions locally.

This skill is content-only. It does not move task folders between stages, transition Jira tickets, or know anything about branches — the `task-workflow` skill owns lifecycle.

## When to invoke

The user wants to:
- Draft the initial technical plan for a task whose requirements are roughly settled
- Refine an existing `plan.md` after an architecture conversation
- Talk through design decisions, tradeoffs, or module boundaries
- Stress-test a plan (consider pairing with the `grill-me` skill)

## What `plan.md` is NOT

- **Not a file-by-file edit list.** Do not enumerate the specific files to touch.
- **Not a code-snippet appendix.** No Swift / Go / TS blocks. Restate the intent in prose; the implementer will write the code.
- **Not a phased implementation checklist.** Don't write "Phase 1 / Phase 2 / Phase 3" lists of edits. Implementation order is decided during implementation. If sequencing matters *architecturally* (e.g. "the BE contract must merge before the iOS PR can ship"), record it under **Risks & open questions** as a dependency, not as a phase.

Pinning down implementation details at planning time produces brittle plans and tunnels the implementer's vision so anything not listed in the plan gets skipped. Trust the implementer to derive concrete edits from the architecture, the existing codebase, and the acceptance criteria.

## Where the file lives

Find the most relevant task folder under `./tmp/`:
- If there is exactly one active task (`./tmp/active/<task>/`), use it.
- Otherwise look at the draft folders (`./tmp/draft/<task>/`).
- If multiple candidates exist or no task folder is obvious, ask the user which task this is for. Do not guess.

Before drafting, read `requirements.md` in the same folder. A plan written against vague or missing requirements is a plan that will pivot mid-implementation — if `requirements.md` is missing or thin, point the user at the `requirements` skill first.

Write or edit `./tmp/<stage>/<task-id>-<slug>/plan.md`. If the file does not exist, create it from the template below. If it does exist, edit it in place — preserve any content the user has already written, and ask before deleting sections.

## Template

```markdown
# <Ticket>: <Title>

## Context

One paragraph: pointer to `requirements.md` and a one-sentence framing of the
goal. Don't restate requirements — link to them.

## Prior art (optional)

If there was a POC, a previous abandoned attempt, an ADR, or a related ticket
whose lessons inform this design, summarise the takeaway in 1–3 bullets and
link to the source. The plan itself should still stand on its own — a reader
should not need to open the POC to understand the chosen solution.

## Architecture overview

The shape of the change, end-to-end. A diagram (mermaid, ASCII, or a sequence
description) is usually the most efficient form here. Cover:
- Which modules / layers are involved (Domain / Foundation / Platform / App
  for iOS; analogous boundaries in other projects)
- How data flows between them for the primary scenario
- Where the new responsibility lives, and where existing responsibilities are
  reused vs extended

## Module / layer breakdown

For each affected boundary, describe in 1–4 sentences: what responsibility
this layer holds for this feature, what it depends on, what it exposes. Name
modules and protocols by their existing names where they exist; do **not**
name new files — call the new responsibility by its role ("a parser for the
deeplink", "a service that emits task-status updates"), not its filename.

## Design decisions

For each non-obvious decision, write one short subsection:
- **What**: the decision in one sentence.
- **Why**: the constraints / requirements that drove it.
- **Alternatives considered**: 1–3 bullets, each with the reason it was
  rejected. If there were no real alternatives, say so and skip the bullets.

Decisions worth recording: where a new responsibility lives, how state
propagates across screens, sync vs async boundaries, whether a new module is
introduced or an existing one is extended, contract shape with the backend,
error-handling strategy, feature-flag/gating, migration story.

## Risks & open questions

- **Risks**: things that could go wrong at runtime or during rollout, and how
  the design bounds them.
- **Open questions**: things the implementer is expected to resolve at
  implementation time. Frame them so the implementer knows when they've been
  answered (e.g. "Confirm whether `X` re-uses the existing parser or needs a
  new one — decided at the first call site that surfaces the constraint").

## Out of scope

Bulleted list of things this task explicitly does not address, with a
one-line reason each. Helps the implementer resist scope creep and helps the
reviewer keep their lane.
```

## Drafting rules

- **No file paths in the body** except when referencing existing, unchanged anchors that the implementer needs to find (e.g. "extend the existing `DeepLinkParserManager` registration chain"). If you find yourself writing `Domain/.../FooBar.swift`, you're probably specifying implementation, not architecture.
- **No code snippets.** Prose only.
- **Scale to complexity.** A two-file fix doesn't need every section — Context plus a short Architecture paragraph may be enough. A new module needs the full template.
- **Surface ambiguities.** When a real decision is unresolved, put it in **Risks & open questions** with a frame for how it'll be resolved at implementation time — don't paper over it with vague language.

## Hand-off

When the plan is solid enough that someone can start implementing, the user can run `/implement <task-id>` (which activates the task and executes against the plan and requirements). Verification commands, branch creation, and final-step handoff (MR/PR, archive, retrospective) all live elsewhere — `task-workflow` owns lifecycle, `/implement` owns execution, `/ship-it` owns wrap-up.
