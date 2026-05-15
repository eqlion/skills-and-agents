---
name: localisation-extraction
description: Extracts localisation strings from a Figma frame or a local text file and writes them to a JSON file. Prompts for output file path and key prefix. Handles dynamic value placeholders, percent escaping, and special formatting tags. Use when extracting UI strings from Figma designs or plain text sources for localisation. Do not use for importing existing translation files or updating already-created JSON localisation files.
---

# Localisation Extraction

Extracts all text strings from a Figma frame or a local text file and writes them as a structured JSON localisation file.

## Step 1: Determine input source

Ask the user (or infer from context) which input source to use:

- **Figma** — if the user references a selected Figma frame or asks to extract from a design.
- **Local file** — if the user provides a file path (e.g. a `.txt` file with one string per line).

Proceed to the matching sub-step below.

### 1a: Extract from Figma (optional — skip if using a local file)

1. Check that the Talk to Figma MCP tools (`mcp__talk-to-figma__*`) are available. If not, inform the user and fall back to asking for a local file path.
2. Call `mcp__talk-to-figma__get_selection` to retrieve the currently selected frame or node.
3. Call `mcp__talk-to-figma__scan_text_nodes` on the selected node to get all text content, including node IDs and any styling metadata.
4. Note which text nodes have mixed styles (different fonts, weights, or colors within the same string) — these require `<N></N>` tag wrapping. Read `references/formatting-rules.md` for the full tagging spec.
5. Build the strings array: each entry is `{"text": "...", "nodeId": "...", "styledRanges": [...]}`.

### 1b: Extract from local file (optional — skip if using Figma)

1. Read the file at the path provided by the user.
2. Split the content into individual strings. Default: one string per non-empty line. If the file has a different structure, ask the user how to split it.
3. **Detect multi-language content**: If the file contains strings in more than one language (e.g. both English and Arabic/RTL text), group them by language. Inform the user and ask if they want separate output files per language (e.g. `en.json` and `ar.json`). If yes, store each language group separately and repeat Steps 2–4 for each language, reusing the English-derived keys for all other language files.
4. Build the strings array for each language group: each entry is `{"text": "..."}`. No `styledRanges` are available from plain text — omit the field.

## Step 2: Collect user inputs

1. Ask the user: *"What file path should the JSON be written to?"*
2. Ask the user: *"What prefix should be used for all keys (e.g. `checkout`, `virtualCard`)?"*
3. Store both as `{outputPath}` and `{prefix}`.

## Step 3: Transform strings

Read `references/formatting-rules.md` if any string appears to contain dynamic values or mixed formatting.

Strip any trailing dot from `{prefix}` before passing it to the script (e.g. `layout.banner.` → `layout.banner`).

The script lives in the skill's own directory — use an absolute path:

```
python3 ./scripts/transform-strings.py --prefix "{prefix}" --strings-json '<raw_strings_json>'
```

(Adjust the path to the script's location in your installation, e.g. `~/.claude/skills/localisation-extraction/scripts/transform-strings.py`.)

The script outputs a JSON object mapping keys to transformed values.

**Note**: The script cannot derive camelCase keys from non-Latin scripts (Arabic, etc.) and will produce `unknown`, `unknown2`, etc. For non-English language files, skip running the script and build the JSON manually, reusing the English-derived keys mapped to the translated values.

If the script fails or a string's transformation is ambiguous (e.g. unclear whether a value is dynamic, or which parts have special formatting), ask the user to clarify before continuing.

## Step 4: Write JSON file

1. Write the JSON object produced by the script to `{outputPath}` with 4-space indentation.
2. Confirm to the user: *"Written N strings to {outputPath}."*

## Error Handling

- If `mcp__talk-to-figma__get_selection` returns no selection, ask the user to select a frame in Figma and retry, or offer to use a local file instead.
- If `mcp__talk-to-figma__scan_text_nodes` returns no text nodes, inform the user the selected frame contains no text.
- If the local file cannot be read, report the error and ask the user to verify the path.
- If `transform-strings.py` exits with a non-zero code, print the `stderr` output to the user and ask for clarification.
- If any string contains a `%` that is not clearly part of a dynamic value, ask the user whether to treat it as literal (escape to `[%]`) or dynamic.
