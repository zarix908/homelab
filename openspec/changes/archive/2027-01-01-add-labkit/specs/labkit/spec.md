# Labkit spec delta

## Purpose

Labkit lets operators carry the repository's selected CLI tools to a Linux amd64 workstation in one executable.

## ADDED Requirements

### Requirement: Portable toolkit
The build SHALL produce a Linux amd64 AppImage containing pinned versions of sops, age, age-keygen and uv, excluding Python, pip and operator secrets.

#### Scenario: Use the image alone
- **WHEN** the operator copies only the executable to a Linux amd64 workstation without Docker or the four tools installed
- **THEN** each bundled tool can report its version offline

### Requirement: Verified inputs
The build SHALL verify downloaded tool and packaging artifacts against committed SHA-256 digests before use.

#### Scenario: Bad download
- **WHEN** a downloaded artifact differs from its expected digest
- **THEN** the build identifies the failed artifact and exits unsuccessfully without replacing any existing image

### Requirement: Launcher interface
Labkit SHALL provide help, version and inventory commands and restrict dispatch to the four bundled tools.

#### Scenario: Inspect the toolkit
- **WHEN** the operator runs `labkit --list`
- **THEN** stdout contains exactly the four tool names, one per line

#### Scenario: Identify the launcher
- **WHEN** the operator runs `labkit --help` or `labkit --version`
- **THEN** the launcher prints usage or its own version respectively and exits successfully

#### Scenario: Reject an invalid selector
- **WHEN** the operator supplies no selector, an unknown command or a path such as `/bin/sh`
- **THEN** Labkit exits nonzero with a diagnostic on stderr without executing another tool

### Requirement: Transparent execution
Labkit SHALL support both `labkit <tool> [args...]` and `<tool> [args...]` via symlink, preserving tool arguments, working directory, caller configuration, standard streams and normal exit codes.

#### Scenario: Direct execution
- **WHEN** the operator pipes data to `labkit age` with a recipient file whose relative path contains spaces
- **THEN** the bundled age reads that file from the caller's directory and writes ciphertext to stdout without launcher output

#### Scenario: Symlink execution
- **WHEN** the operator invokes the uv symlink with an invalid uv option
- **THEN** stderr and exit code match direct invocation of the bundled uv with that option

### Requirement: FUSE-free operation
Labkit SHALL support explicit extraction and execution without FUSE or elevated privileges.

#### Scenario: Run unprivileged
- **WHEN** the operator runs `labkit --appimage-extract-and-run sops --version` without FUSE in an environment with executable temporary storage
- **THEN** the bundled sops reports its version successfully

### Requirement: Go Task lifecycle
The repository SHALL expose build, test and clean commands from the root Taskfile.

#### Scenario: Build and verify
- **WHEN** the operator runs `task labkit:build` followed by `task labkit:test`
- **THEN** the build creates `.bin/labkit` and four relative tool symlinks and the test command fails if any tool fails its smoke test

#### Scenario: Clean generated outputs
- **WHEN** the operator runs `task labkit:clean` twice
- **THEN** both calls succeed and remove only Labkit-generated files, preserving unrelated files in `.bin/` and `secrets/`
