---
name: ios-project-commands
description: Handles iOS project regeneration, building, and simulator installation. Use when the user asks to regenerate the Xcode project, build the app, or install the app on a simulator. Do not use for running tests, linting, formatting, or CI/CD pipeline operations.
---

# iOS Project Commands

## Procedures

**Step 1: Identify the requested operation**

Determine which operation the user is requesting:
- **Regenerate** — recreate the Xcode project from Tuist manifests
- **Build** — compile the app for a simulator
- **Install** — install a built app onto a simulator
- **Combined** — any combination of the above (e.g., "build and install", "regenerate and build")

If the operation is ambiguous, ask the user to clarify.

**General rule — background execution:** Always run build, regeneration, and install commands as background tasks (`run_in_background: true` in the Bash tool). These commands take significant time — running them in the background lets you continue working while waiting for results.

**Step 2: Regenerate the project (if requested)**

Run the following command:

```bash
make project CI=true
```

This regenerates the Xcode project without opening Xcode. Always run this after adding, moving, or removing source files.

**CRITICAL: `CI=true` is mandatory.** Running bare `make project` will open Xcode and hijack the foreground — never run it without `CI=true`.

**Step 3: Build the project (if requested)**

1. Resolve the simulator ID by running `xcrun simctl list devices available iOS` and selecting the device the user specified. Default to **iPhone 17 Pro** running **iOS 26.2** unless told otherwise.
2. Determine the scheme and configuration. Defaults (adjust to your project):
   - **Scheme**: `YourApp (staging)`
   - **Configuration**: `Debug-Staging`

   **Note:** these defaults are for `build_local` / device install. Running tests may use a different scheme + config (e.g. `YourApp (production)` / `Debug-Production`, per fastlane's `tests` lane). A "build then test" sequence therefore populates two separate derived-data trees — see the `ios-running-tests` skill.

**CRITICAL — derived data path is fixed:** Always pass `-derivedDataPath ~/Library/Developer/Xcode/DerivedData` exactly as written in the command below. Never substitute `/tmp/...`, a per-task suffix (`PROJ-XXXX-DD`), `$TMPDIR`, or any other location — even for "isolation," "parallel runs," or "to avoid clobbering." Why: `/private/tmp` is not auto-cleaned on macOS, so ad-hoc derived-data dirs there silently accumulate tens of GB per task. The default location is shared on purpose; Xcode handles invalidation correctly. The same rule applies in the `ios-running-tests` skill — only the canonical path, nothing else.

3. Run the build command:

```bash
/bin/zsh -c 'set -o pipefail && xcodebuild ARCHS=arm64 VALID_ARCHS=arm64 ONLY_ACTIVE_ARCH=NO DEBUG_INFORMATION_FORMAT=dwarf COMPILER_INDEX_STORE_ENABLE=NO -scheme "<SCHEME>" -configuration <CONFIGURATION> -workspace ./your-ios-app/YourApp.xcworkspace -destination "platform=iOS Simulator,id=<SIMULATOR_ID>" -derivedDataPath ~/Library/Developer/Xcode/DerivedData -disableAutomaticPackageResolution -parallelizeTargets -jobs 8 build 2>&1 | tee ~/Library/Developer/Xcode/DerivedData/build.log | xcbeautify -qq'
```

Replace `<SCHEME>`, `<CONFIGURATION>`, and `<SIMULATOR_ID>` with the resolved values.

**Step 4: Install on simulator (if requested)**

1. If the simulator ID was not resolved in Step 3, resolve it the same way (default: iPhone 17 Pro, iOS 26.2).
2. Determine the path to the `.app` bundle. For the default staging build:
   ```
   ~/Library/Developer/Xcode/DerivedData/Build/Products/Debug-Staging-iphonesimulator/YourApp.app
   ```
   For other configurations, adjust the `Products/<CONFIGURATION>-iphonesimulator/` segment accordingly.
3. Run the install command:

```bash
xcrun simctl install <SIMULATOR_ID> <PATH_TO_APP>
```

## Error Handling

* If `make project CI=true` fails, check that the expected Tuist version is installed and the working directory is the project root.
* If the build fails, inspect the build log at `~/Library/Developer/Xcode/DerivedData/build.log` for details.
* If `xcrun simctl install` fails with "device not found", re-run `xcrun simctl list devices available iOS` to verify the simulator ID.
* If `xcrun simctl install` fails with "unable to find app", verify the `.app` path exists — the build may have used a different configuration folder.

## Troubleshooting

For the following situations, read [troubleshooting.md](troubleshooting.md):
- Build fails with `Cycle in dependencies between targets ...` (especially on the first build of a session)
- Need to delete, move, or create project files and `mcp__xcode__Xcode{RM,MV,MakeDir}` returns `Path not found in project structure`
- Deciding between `mcp__xcode__Xcode*` file ops and plain filesystem commands
