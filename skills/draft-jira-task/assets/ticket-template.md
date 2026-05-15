**Title:** <human-readable title, no commit prefix, no leading emoji>

**Type:** <Task | Story | Bug | Chore>
**Project:** <KEY>
**Parent:** <PARENT-KEY or "—">
**Mobile Platform:** <iOS | Android | Both | omit>
**Story points:** <integer>
**Assignee:** <name or "me">

## Description

<2–4 sentences. Cite concrete file paths, symbol names, line counts. State the current pain — what is hard to maintain, what is duplicated, what fails. Avoid speculation.>

## Goal

<One sentence. What changes for the codebase or the user when this is done.>

## Scope

- <Bullet list of concrete changes. Reference files and symbols.>
- <Each bullet is independently verifiable.>

## Out of scope

- <Things a reviewer might assume are included but are not.>
- <Adjacent refactors deferred to a separate ticket.>

## Acceptance criteria

- <Observable, testable criteria. "X is done", "Y returns Z", "no grep hits for W outside the constant definition".>
- <Build / lint / test gates if relevant.>

## Testing

<One of: explicit test plan; or a note like "No additional testing required — verified during the next regression cycle" for pure refactors.>
