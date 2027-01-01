# Design

## Context

The repository has no existing executable, build system or deployment code. The first consumer is an operator running commands from a Linux amd64 workstation. See proposal.md for the scope.

## Goals / Non-Goals

**Goals**

Keep the executable relocatable, keep operator files outside the build context and allow direct use in pipelines. Support only Linux amd64.

**Non-Goals**

No ARM builds, release hosting, bootstrap installer, Python environment or managed-host runtime. Bundled uv remains a standalone CLI. Future pyinfra tasks will select system Python.

## Decisions

### Separate the build environment from execution

Use Docker with a digest-pinned Linux amd64 builder and a build context limited to `tools/labkit/`. A native build would require each maintainer to manage Rust and AppImage tooling. Running the tools inside Docker would also require mapping credentials and working directories. Export only the finished AppImage to a staging directory.

### Lock and assemble a minimal AppDir

Commit exact release URLs, versions, archive members and SHA-256 digests in `tools.lock.yaml`. Verify before execution or unpacking, including appimagetool and its explicitly supplied Type 2 runtime. Use a shared age release for both age programs. Prefer static Linux amd64 assets and check runtime dependencies in a clean environment. Package only the Rust AppRun, four binaries under `usr/bin/`, required metadata and license files. Use extraction for build tools so the builder needs no FUSE mount.

### Dispatch without a shell

Compile AppRun for musl using the Rust standard library. Inspect the basename of the runtime's `ARGV0` before resolving symlinks. A recognized tool name selects that tool and retains all arguments. Otherwise parse the first argument as a launcher option or exact tool name. Use a single fixed mapping for help, inventory and absolute paths under `APPDIR/usr/bin`. Avoid PATH lookup to prevent recursion through local links.

Use OS-native arguments and Unix `CommandExt::exec` to replace AppRun while inheriting the caller's directory, environment and streams. Report selection and execution errors to stderr. The outer runtime handles its own reserved AppImage options before AppRun starts.

### Publish locally through Go Task

Include `tools/labkit/Taskfile.yml` under the root `labkit` namespace. Check output collisions before installing. Stage on the destination filesystem, smoke-test, then rename the verified executable into place. Relative links point to `labkit` so the directory can move. Limit cleanup to known generated paths and matching links.

## Risks / Trade-offs

- Missing FUSE prevents ordinary startup before Rust runs. Document and test `--appimage-extract-and-run` with an executable temporary directory. Extraction adds latency.
- A host tool could mask a packaging error. Exercise the copied image offline in a minimal environment and compare versions against the manifest.
- A real identity could leak into fixtures. Use disposable test identities in temporary storage and exclude repository secrets from the build context.

## Migration Plan

There is no prior installation to migrate. Run the build and test tasks before adoption. Clean generated files to remove the first installation or restore a previously verified image to roll back an update.
