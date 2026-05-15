---
description: Wrap up an implemented task — draft MR description, push, open MR, move Jira to review, write retrospective, archive task, update wiki
---

The task implementation is complete. Run the post-implementation handoff sequence in this exact order. Do not skip steps. If a step fails, stop and surface the error before continuing.

1. **Draft the MR description** — invoke the `mr-description` skill. Respect the project's MR title rules in your project memory file (`AGENTS.md` / `CLAUDE.md` / equivalent) (e.g. `[PROJ-XXXX] {commit-style title}` for one repo flavor, `PROJ-XXXX | {commit-style title without emoji}` for another).
2. **Push the branch** — push the current feature branch to its remote. Use `git ls-remote origin <branch>` first; if empty, a plain `git push -u origin <branch>` is sufficient (no force-push needed).
3. **Open the MR** — create the merge request using the title and description drafted in step 1. Use `glab` for GitLab repos.
4. **Move the Jira task to review** — transition the `PROJ-XXXX` task referenced by the branch name to the review status via the Atlassian tools.
5. **Write the retrospective** — invoke the `retrospect` skill to write `retrospection.md` into the active task folder before it is archived.
6. **Archive the task** — invoke the `task-workflow` skill to archive the active task folder.
7. **Update the wiki** — invoke the `update-wiki` skill to capture any reusable insights from the session.

**Notes:**
- Derive the `PROJ-XXXX` id from the current branch name (`{type}/PROJ-XXXX`). If it is missing, stop and ask.
- Do not create a new commit as part of this command — assume implementation commits already exist.
- If the user passes arguments to `/ship-it`, treat them as overrides or extra context for the MR description step.
