# Tasks

## 1. Rust launcher

- [x] 1.1 Create the Rust crate in `tools/labkit/` with a committed Cargo lockfile. Run locked tests for help, version, the four-name inventory and rejection of missing, unknown and path selectors.
- [x] 1.2 Implement direct and symlink selection using ARGV0 and exec from APPDIR. Test with fixture executables and a conflicting PATH entry to verify argument boundaries, directory, environment, streams and exit status.

## 2. Verified Linux amd64 AppImage

- [x] 2.1 Pin the builder by digest and record the tool, packaging and runtime downloads in `tools.lock.yaml`. Test that corrupt input fails verification before extraction and identifies the artifact.
- [x] 2.2 Build the musl launcher and assemble the Type 2 image in Docker using only the toolkit directory as context. Inspect the extracted payload for amd64 binaries, licenses and absence of Python, pip and private files.
- [x] 2.3 Run the copied executable offline as an unprivileged user without FUSE or host tools. Verify all four versions against the manifest using extract-and-run.
- [x] 2.4 Document the pinned inputs, update procedure and temporary storage requirements in `tools/labkit/README.md`. Verify the documented FUSE-free command prints the SOPS version.

## 3. Go Task integration

- [x] 3.1 Wire the root Taskfile to `tools/labkit/Taskfile.yml` and ignore generated outputs. Run `task labkit:build` twice and verify the executable and four relative links. Simulate a digest failure and verify the previous image remains unchanged.
- [x] 3.2 Add `task labkit:test` for both invocation forms. Verify each version, compare invalid uv option diagnostics and exit codes, and round-trip piped data with a temporary age identity and a relative recipient path containing spaces. Check that a broken tool fails the suite.
- [x] 3.3 Add `task labkit:clean` and run it twice in a fixture repository. Verify unrelated files in `.bin/` and `secrets/` survive and generated outputs are gone.
- [x] 3.4 Document build prerequisites, direct and symlink examples, testing and cleanup. Follow the instructions from the repository root on Linux amd64 and verify each command succeeds.
