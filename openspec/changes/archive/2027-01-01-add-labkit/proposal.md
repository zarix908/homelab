# Proposal

## Why

A fresh management workstation needs the same tools for encrypted configuration and Python dependency management as the original machine. One portable executable lets the operator carry those tools together and invoke them from Go Task.

## What Changes

- Package pinned versions of `sops`, `age`, `age-keygen` and `uv` in one Linux amd64 AppImage.
- Provide a Rust launcher for explicit subcommands and tool-name symlinks, including a way to run without FUSE.
- Add Go Task commands for a containerized build, verification of downloads, integration tests and cleanup.

## Capabilities

### New Capabilities

- `labkit` covers building, verifying and running the workstation toolkit.

### Modified Capabilities

## Impact

Add sources in `tools/labkit/`, a root Taskfile and ignored outputs under `.bin/`. Docker is a build dependency. The operator supplies Go Task and system Python for later infrastructure workflows. Release downloads, pyinfra setup, credential management and changes to managed hosts are outside this change.
