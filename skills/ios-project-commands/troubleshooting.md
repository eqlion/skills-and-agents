# iOS Project Commands — Troubleshooting

## Cycle in dependencies on first build of a session

If `xcodebuild` reports something like:
```
error: Cycle in dependencies between targets 'OTP' and 'CardPlatformContracts';
       building could produce unreliable results.
```

…on the first build attempt of a session, this is almost certainly a stale Tuist/DerivedData artifact, **not** a real graph problem. The same cycle exists on the mainline branch if you `git stash && git checkout <mainline> && xcodebuild ...`, which is a useful sanity check.

**Recovery (try in order, each step adds ~10 minutes):**

1. First try regenerating just the project:
   ```bash
   make project CI=true
   ```
   Sometimes the cycle is purely in Tuist's generated `.xcodeproj` and a fresh regen fixes it.

2. If that doesn't work, do a full clean + init:
   ```bash
   make clean && make init
   ```
   `make clean` removes Tuist caches, generated files, **and** the standard Xcode DerivedData (the location used by `mcp__xcode__BuildProject` and Xcode itself). `make init` regenerates everything from a clean slate.

3. **Only relevant if you're driving the build via a manual `xcodebuild` command** (not `mcp__xcode__BuildProject`) that writes to a non-default DerivedData location: `make clean` does **not** touch alternate DerivedData paths. If the cycle persists after step 2, wipe that custom DerivedData directory:
   ```bash
   rm -rf <path-to-custom-DerivedData>
   ```
   The next manual build's `mkdir -p` will recreate the directory.

   If you're using `mcp__xcode__BuildProject`, skip this step — `make clean` already covers that DerivedData location.

**Do not** waste time bisecting your branch changes for a cycle introduced by a fresh DerivedData state. If all the relevant steps above don't fix it, *then* investigate the actual dependency graph.

## Deleting, moving, or creating files in Tuist projects

`mcp__xcode__XcodeRM` works only with hand-managed `.xcodeproj` files. Tuist projects (which is most of this codebase) generate the project from the filesystem, so the MCP tool can't find the path:

```
{"data":"Path not found in project structure: ...","type":"error"}
```

**For Tuist sources, delete files directly with `rm` or `rm -rf`:**
```bash
rm -rf Domain/SomeFeature/Sources/SomeComponent
```

Then regenerate the project so Xcode picks up the deletion:
```bash
make project CI=true
```

The same applies to `mcp__xcode__XcodeMV` for renames/moves and `mcp__xcode__XcodeMakeDir` for new directories — **none of them work for Tuist source files**. Use `mv` / `mkdir -p` and run `make project CI=true` after.

## When to use mcp__xcode file ops

The `mcp__xcode__Xcode{RM,MV,Write,MakeDir}` tools are useful when:
- You're editing a file that Xcode currently has open (avoids the "file changed externally, reload?" prompt)
- The change doesn't add/remove files from the project (e.g. content edits to existing files)

For structural changes (new files, deletions, moves) in Tuist projects, always use filesystem commands + `make project CI=true`.
