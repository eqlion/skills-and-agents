---
name: commit
description: Creates git commits using git-cz in non-interactive mode. Analyzes diffs, splits changes into logical commits when appropriate, and drafts conventional commit messages. Use when the user asks to commit changes, create a commit, or save work to git. Do not use for pushing, pulling, rebasing, creating branches, creating PRs, or other non-commit git operations.
---

# Git Commit with git-cz

## Procedures

**Step 1: Assess the working tree**

1. Run `git status` to list all staged, unstaged, and untracked files.
2. Run `git diff` to inspect unstaged changes.
3. Run `git diff --cached` to inspect already-staged changes.
4. Run `git log --oneline -10` to see recent commit style and scope conventions.

**Step 2: Plan commits**

1. Analyze the changed files and diffs to determine if the changes should be split into multiple logical commits.
2. Group changes by logical unit — e.g., a feature addition, a bug fix, a refactor, or test additions. Each group becomes one commit.
3. If all changes belong to a single logical unit, plan a single commit with all files.
4. Decide whether to ask the user for approval or proceed automatically:
   - **Proceed without asking** if all changes clearly belong to a single commit, or if the split into multiple commits is unambiguous (each group is self-contained and there is no reasonable alternative grouping).
   - **Ask the user for approval** if the grouping is ambiguous, there are multiple reasonable ways to split the changes, or you have questions about intent, scope, or ordering. Present each planned commit with its files, type, scope, and subject, then wait for approval before proceeding to Step 3.

**Step 3: Execute commits**

For each planned commit, in order:

1. Stage the relevant files using `git add <file1> <file2> ...`. Prefer adding specific files by name. Never use `git add -A` or `git add .`.
2. Run the commit command:

```bash
git cz --non-interactive --type "<type>" --subject "<subject>" [--scope "<scope>"] [--body "<body>"]
```

3. Run `git status` after the final commit to verify success.

## git-cz Reference

**Command format:**
```bash
git cz --non-interactive --type "<type>" --subject "<subject>" [--scope "<scope>"] [--body "<body>"] [--breaking "<description>"]
```

**Output format:** `{type}{scope}: {emoji}{subject}`

**Available types:**
| Type       | Emoji | Use for                                          |
|------------|-------|--------------------------------------------------|
| feat       | 🎸    | A new feature                                    |
| fix        | 🐛    | A bug fix                                        |
| refactor   | 💡    | Code change that neither fixes a bug nor adds a feature |
| chore      | 🤖    | Build process or auxiliary tool changes           |
| docs       | ✏️     | Documentation only changes                        |
| test       | 💍    | Adding missing tests                             |
| style      | 💄    | Markup, white-space, formatting                  |
| ci         | 🎡    | CI related changes                               |
| perf       | ⚡️    | Code change that improves performance            |

**Constraints:**
- Subject must be 3–64 characters (this is the `--subject` value only, not including type/scope/emoji prefix).
- Subject must use imperative mood (e.g., "add auth flow", not "added auth flow" or "adds auth flow").
- **Never include emojis in the subject.** The only emoji in the final commit message is the one git-cz prepends from the type table above. Do not add additional emojis to `--subject`, `--scope`, or `--body`.
- Scope is optional. Derive it from the module or area affected (e.g., `auth`, `payments`, `core`). Use recent `git log` output as reference for scope conventions.

## Error Handling

- If `git cz` is not found, fall back to a manual `git commit -m` using the same message format: `{type}({scope}): {emoji} {subject}`.
- If a commit fails due to a pre-commit hook, inspect the error output, fix the issue, re-stage the files, and create a new commit. Do not amend.
- If staging fails because a file no longer exists, re-run `git status` and adjust the plan.

## Related

- For drafting the accompanying GitLab MR description (template, 15-line cap, structure rules), use the **`mr-description`** skill after committing.
