#!/usr/bin/env python3
"""
transform-strings.py

Transforms raw Figma text strings into localisation-ready JSON keys and values.

Usage:
    python3 transform-strings.py --prefix <prefix> --strings-json '<json>'

Input JSON format:
    A JSON array of objects: [{"text": "...", "nodeId": "...", "styledRanges": [...]}, ...]

    styledRanges (optional): list of {"start": int, "end": int} character ranges
    that have distinct formatting within the string (used for <N></N> tags).

Output:
    A JSON object written to stdout: {"prefix.key": "transformed value", ...}
    On error: descriptive message on stderr, exit code 1.
"""

import argparse
import json
import re
import sys


def to_camel_case(text: str) -> str:
    """Convert a text string to a camelCase identifier."""
    # Strip non-alphanumeric characters (keep spaces for splitting)
    cleaned = re.sub(r"[^a-zA-Z0-9 ]", " ", text)
    words = cleaned.split()
    if not words:
        return "unknown"
    result = words[0].lower()
    for word in words[1:]:
        result += word.capitalize()
    # Truncate to a reasonable length
    return result[:40]


def make_unique_key(base: str, existing: set) -> str:
    """Ensure a key is unique by appending a numeric suffix if needed."""
    key = base
    counter = 2
    while key in existing:
        key = f"{base}{counter}"
        counter += 1
    return key


def apply_styled_ranges(text: str, styled_ranges: list) -> str:
    """
    Wrap distinctly styled character ranges with <N></N> tags.
    styled_ranges: list of {"start": int, "end": int}, ordered by appearance.
    """
    if not styled_ranges:
        return text

    # Sort ranges by start position
    ranges = sorted(styled_ranges, key=lambda r: r["start"])

    result = []
    cursor = 0
    tag_index = 0

    for r in ranges:
        start, end = r["start"], r["end"]
        if start > cursor:
            result.append(text[cursor:start])
        result.append(f"<{tag_index}>{text[start:end]}</{tag_index}>")
        tag_index += 1
        cursor = end

    if cursor < len(text):
        result.append(text[cursor:])

    return "".join(result)


def escape_percent(text: str) -> str:
    """
    Escape literal '%' as '[%]', but leave '[%s:...]' dynamic placeholders intact.
    Must be called AFTER dynamic placeholder substitution is complete.
    """
    # Replace standalone % not already inside a [%s:...] placeholder
    # Strategy: split on existing placeholders, escape in non-placeholder segments
    placeholder_re = re.compile(r"\[%s:[^\]]+\]")
    parts = placeholder_re.split(text)
    placeholders = placeholder_re.findall(text)

    escaped_parts = [p.replace("%", "[%]") for p in parts]

    # Reconstruct
    result = ""
    for i, part in enumerate(escaped_parts):
        result += part
        if i < len(placeholders):
            result += placeholders[i]
    return result


def transform_string(text: str, styled_ranges: list) -> str:
    """Apply all transformations to a single string."""
    # 1. Apply styled range tags
    result = apply_styled_ranges(text, styled_ranges)
    # 2. Escape remaining literal % signs
    result = escape_percent(result)
    return result


def main():
    parser = argparse.ArgumentParser(description="Transform Figma strings for localisation.")
    parser.add_argument("--prefix", required=True, help="Key prefix (e.g. 'checkout')")
    parser.add_argument("--strings-json", required=True, dest="strings_json",
                        help="JSON array of string objects")
    args = parser.parse_args()

    try:
        strings = json.loads(args.strings_json)
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON in --strings-json: {e}", file=sys.stderr)
        sys.exit(1)

    if not isinstance(strings, list):
        print("ERROR: --strings-json must be a JSON array.", file=sys.stderr)
        sys.exit(1)

    output = {}
    used_keys = set()

    for item in strings:
        if not isinstance(item, dict) or "text" not in item:
            print(f"WARNING: Skipping invalid item: {item}", file=sys.stderr)
            continue

        text = item["text"].strip()
        if not text:
            continue

        styled_ranges = item.get("styledRanges", [])

        # Generate key
        essence = to_camel_case(text)
        base_key = f"{args.prefix}.{essence}"
        key = make_unique_key(base_key, used_keys)
        used_keys.add(key)

        # Transform value
        value = transform_string(text, styled_ranges)
        output[key] = value

    print(json.dumps(output, indent=4, ensure_ascii=False))


if __name__ == "__main__":
    main()
