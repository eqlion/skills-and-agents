---
name: ios-running-tests
description: Runs iOS tests and interprets results from xcodebuild test. Use when executing unit, MVI, snapshot, or navigation tests, checking results, or diagnosing non-flake failures like "No result" states. Do not use for writing tests (see ios-testing) or UI test debugging (see ios-debug-ui-tests).
---

# iOS Running Tests

Covers **executing** iOS tests and **interpreting their output**. For authoring guidance (patterns, fakes, MVITestCase, snapshot APIs) see `ios-testing`. For XCUITest failures see `ios-debug-ui-tests`.

## Procedures

**Step 1: Resolve the simulator UDID**

Do **not** pass `-destination 'platform=iOS Simulator,name=iPhone 14,OS=16.4'` to xcodebuild. CoreSimulator periodically renames the target device (e.g. to `Snapshot iPhone 14` after a snapshot-test run pins it via `BaseSnapshotTestCase.checkEnvironments()`), and the `name=` form silently fails with "destination not found" when that happens.

Resolve the UDID first, then pass `id=<UDID>`:

```bash
xcrun simctl list devices "iOS 16.4" | grep -iE 'iPhone 14 \(|Snapshot iPhone 14 \('
```

Pick the UDID from the matching line (either name is fine — they're the same device). Then use `-destination "platform=iOS Simulator,id=<UDID>"`.

If no iPhone 14 / iOS 16.4 device exists, stop and inform the user — do not retry with a different model or OS. Snapshot tests will fail on any other simulator.

**Step 2: Run the tests**

Use `xcodebuild test` via the Bash tool. Never call `make test`, `swift test`, or `mcp__xcode__RunSomeTests`.

Always use the `YourApp (production)` scheme with the `Debug-Production` configuration — this matches fastlane's `tests` lane (see `fastlane/Fastfile` → `default_scheme`). Do not discover schemes per-module — the production scheme covers all test targets in the workspace, and `-only-testing` selects the specific target.

**Do not use `Release-*` configurations.** Release configs strip `-enable-testing`, so `@testable import` fails at compile time. Always use `Debug-Production` (or `Debug-Staging` if explicitly asked).

**`-only-testing` + `bundle_loader` gotcha:** `xcodebuild test` with `-only-testing` skips the main-target link step. If you see `ld: library '.../YourApp.app/YourApp' not found`, run a plain `xcodebuild build` (same scheme/config/destination/derivedDataPath) first to produce the host binary, then re-run the test command.

```bash
set -o pipefail

UDID=$(xcrun simctl list devices "iOS 16.4" | grep -iE 'iPhone 14 \(|Snapshot iPhone 14 \(' | head -1 | grep -oE '[0-9A-F-]{36}')

xcodebuild test \
  -workspace YourApp.xcworkspace \
  -scheme "YourApp (production)" \
  -configuration Debug-Production \
  -destination "platform=iOS Simulator,id=$UDID" \
  -only-testing:<Target>/<TestClass> \
  -only-testing:<Target>/<AnotherTestClass> \
  -derivedDataPath ~/Library/Developer/Xcode/DerivedData \
  2>&1 | xcbeautify -qq
```

Key rules:

- **Background execution:** Always run `xcodebuild test` as a background task (`run_in_background: true` in the Bash tool). Build and test commands take significant time — running them in the background lets you continue working while waiting for results.
- **Configuration:** Use `Debug-Production` by default. Use `Debug-Staging` only if explicitly instructed.
- **Destination:** Resolve the UDID for an `iPhone 14 / iOS 16.4` device and pass `id=<UDID>` — never `name=...`. Snapshot tests **will fail** on any other model/OS. Do not change the target device unless the user explicitly asks.
- **`-only-testing`:** One flag per test target, class, or method. They are **not** comma-separated. Examples:
  - Target only: `-only-testing:ShopTests`
  - Target + class: `-only-testing:ShopTests/Shop_NavigationTests`
  - Target + class + method: `-only-testing:ShopTests/Shop_NavigationTests/test_navigateToDetail`
- **`set -o pipefail`** is mandatory so that a failing `xcodebuild` exit code is not swallowed by the `xcbeautify` pipe.

**CRITICAL — derived data path is fixed:** Always pass `-derivedDataPath ~/Library/Developer/Xcode/DerivedData` exactly as written above. Never substitute `/tmp/...`, a per-task suffix (`PROJ-XXXX-DD`, `PROJ-XXXX-DD2`), `$TMPDIR`, or any other location — even for "isolation," "parallel runs," or "to avoid clobbering the main build." Why: `/private/tmp` is not auto-cleaned on macOS, so ad-hoc derived-data dirs there silently accumulate tens of GB per task. The default location is shared on purpose; Xcode handles invalidation correctly. If a "build then test" flow needs a separate tree because of scheme/config differences, that's still inside the canonical DerivedData root — Xcode namespaces by workspace hash automatically.

**Step 3: Interpret the result**

- **Tests passed** — xcbeautify prints a green summary and the command exits 0.
- **Test assertion failure** — xcbeautify shows the failing test name, file, line, and assertion message. Diagnose from that output.
- **Compile error / "No result"** — the test target failed to build. See Troubleshooting below.
- **Simulator not found** — if xcodebuild reports the destination cannot be found, **stop immediately** and inform the user. Re-resolve the UDID with `xcrun simctl list devices "iOS 16.4"` before retrying. Do not fall back to a different model or OS.

## Troubleshooting

### Tests did not run — compile failure

When xcodebuild exits non-zero but no test results appear, the test target failed to compile. Do **not** assume a simulator issue or flake — do not retry.

**What to do:**

1. Re-run without the `xcbeautify` pipe (or with `-qq` removed) to see the raw compiler output.
2. Common causes:
   - Mock from a `*Testing` module is `internal` due to a missing `public` on the enclosing extension.
   - Test file references a type that was renamed/deleted in the source under test.
   - Init signature drift — production code added/removed a parameter and the test fixture wasn't updated.
3. Fix the compile error and re-run.
