#!/usr/bin/env bash
# PreToolUse hook for Agent calls. When the spawned subagent is Explore,
# nudge the parent to consult the wiki first instead of re-exploring code.
set -e

input=$(cat)
subagent=$(printf '%s' "$input" | jq -r '.tool_input.subagent_type // empty')

if [ "$subagent" != "Explore" ]; then
  exit 0
fi

wiki_dir="$CLAUDE_PROJECT_DIR/wiki"
if [ ! -f "$wiki_dir/index.md" ]; then
  exit 0
fi

projects=$(find "$wiki_dir" -mindepth 2 -maxdepth 2 -name index.md 2>/dev/null \
  | sed "s|$wiki_dir/||; s|/index.md||" | sort | paste -sd, -)

reminder="Wiki reminder before launching Explore: read ./wiki/index.md first"
if [ -n "$projects" ]; then
  reminder="$reminder, then drill into ./wiki/<project>/index.md if relevant (available: $projects)"
fi
reminder="$reminder. If an existing article covers this topic, use it instead of spawning Explore. After exploring, append findings to the wiki and log them in ./wiki/log.md."

jq -nc --arg ctx "$reminder" '{hookSpecificOutput: {hookEventName: "PreToolUse", additionalContext: $ctx}}'
