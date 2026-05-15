# Localisation Formatting Rules

## 1. Key Format

Keys must be in `camelCase`, dot-separated, prefixed with the user-supplied `{prefix}`:

```
{prefix}.{essence}
```

- `{essence}` is a short camelCase summary of the string's meaning (not a word-for-word transcription).
- Keys must be unique within the file.
- Examples:
  - `checkout.continueButton`
  - `virtualCard.expiryDateLabel`
  - `profile.termsAcceptanceBody`

## 2. Dynamic Value Placeholders

Replace any value that varies at runtime with `[%s:_name_]`, where `_name_` describes the value:

| Pattern | Placeholder |
|---|---|
| Money amounts: "AED 100", "$5.00" | `[%s:amount]` |
| Percentages that vary: "5% cashback" | `[%s:cashback]` |
| Dates / durations: "in 4 days", "12 hours" | `[%s:date]` or `[%s:duration]` |
| User names | `[%s:name]` |
| Generic counts | `[%s:count]` |

Use a descriptive `_name_` that matches the semantic meaning. If unsure, ask the user.

## 3. Percent Sign Escaping

- A literal `%` that is **not** part of a dynamic placeholder must be escaped as `[%]`.
- Example: "Up to 30[%] off" (static label), but "Up to [%s:discount] off" (dynamic).
- When ambiguous, ask the user.

## 4. Mixed Formatting Tags

When a text node contains runs with different fonts, weights, or colors, wrap each distinctly formatted segment with zero-based indexed tags:

```
<0>first styled part</0> ... <1>second styled part</1>
```

Rules:
- Only wrap the parts that differ from the surrounding body text.
- Indexes are sequential starting at `0`, ordered by appearance in the string.
- Plain (unstyled) text between tagged segments is written as-is.
- Example source: "By continuing you accept **our terms** and **consent** to the collection..."
- Result: `"By continuing you accept <0>our terms</0> and <1>consent</1> to the collection..."`

If it is unclear which parts have special styling (e.g. Figma metadata is missing), ask the user.
