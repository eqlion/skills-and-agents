#!/usr/bin/env bash
# SessionEnd hook: spawn a fresh headless Claude to mine the transcript for
# wiki-worthy insights. Runs detached so session shutdown isn't blocked.
set -e

input=$(cat)
transcript_path=$(printf '%s' "$input" | jq -r '.transcript_path // empty')
[ -z "$transcript_path" ] && exit 0
[ ! -f "$transcript_path" ] && exit 0

wiki_dir="$CLAUDE_PROJECT_DIR/wiki"
[ ! -d "$wiki_dir" ] && exit 0

claude_bin="${CLAUDE_BIN:-$HOME/.local/bin/claude}"
[ ! -x "$claude_bin" ] && exit 0

log_dir="$CLAUDE_PROJECT_DIR/.claude/logs"
mkdir -p "$log_dir"
log_file="$log_dir/wiki-extract.log"

prompt=$(cat <<EOF
Read the session transcript at: $transcript_path

Your job: extract anything worth saving to the project wiki at $wiki_dir/ — non-obvious gotchas, flows, conventions, decisions, or useful pointers learned during the session. Be conservative; quality over quantity. If nothing notable was learned, exit without modifying any files.

For each insight worth keeping:
1. Check ./wiki/index.md and the relevant ./wiki/<project>/index.md to see if an article already covers it.
2. If yes, update that article (and bump its last_verified date to today).
3. If no, create a new article with frontmatter: title, description, project (or cross-cutting), last_verified (YYYY-MM-DD, today). Add a one-line entry to the appropriate index.md.
4. Append ONE line per CREATE/UPDATE/DELETE to ./wiki/log.md:
   [YYYY-MM-DD HH:MM] CREATE|UPDATE|DELETE ./path
   {one-sentence description}
   Never overwrite existing log entries — append only.

Do not invent content the transcript doesn't support. Skip ephemeral session state, in-progress work, and anything already documented in your project memory file (AGENTS.md / CLAUDE.md / equivalent) or the existing wiki.
EOF
)

cd "$CLAUDE_PROJECT_DIR"
nohup "$claude_bin" -p --permission-mode acceptEdits "$prompt" \
  >> "$log_file" 2>&1 </dev/null &
disown
exit 0
