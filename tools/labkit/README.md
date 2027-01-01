# Labkit

Labkit is a single, relocatable AppImage that carries the repository's
selected CLI tools: `sops`, `age`, `age-keygen` and `uv`. Copy the executable
to a Linux amd64 workstation and run the tools without Docker, a Python
environment or any of the four tools pre-installed.

## What is inside

- `AppRun` - a dependency-free Rust launcher compiled for musl.
- `usr/bin/{sops,age,age-keygen,uv}` - statically linked Linux amd64 binaries.
- `usr/share/doc/labkit/licenses/` - license texts for the bundled tools and
  the launcher.
- Metadata (`labkit.desktop`, `labkit.png`) and the official Type 2 AppImage
  runtime.

The image deliberately excludes Python, pip, credentials and operator files.
Nothing outside `tools/labkit/` is part of the build context, so secrets kept
elsewhere in the repository cannot be copied into the image.

## Pinned inputs

Every downloaded input is recorded in [`tools.lock.yaml`](tools.lock.yaml)
with its exact release URL and SHA-256 digest. The build verifies each artifact
before it is unpacked, executed or copied, and aborts while naming the artifact
if a digest does not match. The Docker base images are pinned by digest in
[`Dockerfile`](Dockerfile).

The pinned versions are:

| Tool | Version | Source |
| --- | --- | --- |
| sops | 3.13.3 | `getsops/sops` |
| age, age-keygen | 1.4.0 | `FiloSottile/age` |
| uv | 0.14.0 | `astral-sh/uv` |
| appimagetool | 1.9.1 | `AppImage/appimagetool` |
| Type 2 runtime | 20251108 | `AppImage/type2-runtime` |

### Updating a pinned version

1. Pick the new version and update its `version` and `url` in
   `tools.lock.yaml`.
2. Download the asset and compute its digest:

   ```sh
   curl -fsSL -o /tmp/asset '<url>'
   sha256sum /tmp/asset
   ```

3. Replace the matching `sha256` value. For a tarball, confirm the archive
   member paths in `members` and `license_members` still exist.
4. Rebuild and test:

   ```sh
   task labkit:build
   task labkit:test
   ```

5. Commit the updated `tools.lock.yaml` and version table. Keep the generated image local.

## Build prerequisites

- Linux amd64.
- Docker (the builder downloads the pinned inputs and assembles the image).
- [Go Task](https://taskfile.dev/) for the `task` commands.

Rust and Python are not required to *build*; the launcher is compiled and the
image assembled inside Docker.

Running `task labkit:test` additionally needs a Rust toolchain (`cargo`) and
Python 3 on the host, because it runs the launcher and lock/verification test
suites directly against the sources.

## Building

From the repository root:

```sh
task labkit:build
```

The build writes the verified AppImage to `tools/labkit/out/labkit`. Failed
verification preserves the previous build. Copy the artifact manually when
ready to use it.

## Using a prebuilt image

From the repository root, copy a trusted Linux amd64 AppImage into place
on a fresh workstation. Only the executable is needed at runtime.

```sh
mkdir -p .bin
install -m 0755 /path/to/labkit .bin/labkit
.bin/labkit --list
```

## Running the tools

Select the tool with the first argument, regardless of the executable name.

```sh
.bin/labkit sops --version
.bin/labkit age --version
.bin/labkit age-keygen --version
.bin/labkit uv --version
```

Labkit preserves the remaining arguments, working directory, environment,
standard streams and exit status. It resolves tools inside the AppImage.

### Without FUSE

Where FUSE is unavailable or mounting is not permitted, run the image with
`--appimage-extract-and-run`:

```sh
.bin/labkit --appimage-extract-and-run sops --version
```

Extraction needs an executable temporary directory with at least 128 MiB
free for this release. The extracted payload uses about 104 MiB. Set
`TMPDIR` to choose the location. With FUSE, omit the flag to avoid
extracting the image on each run.

## Testing

```sh
task labkit:test
```

Runs the Rust launcher tests, the lock/verification tests and an end-to-end
suite against the built image (version checks, argument
handling and a piped-data round trip).

## Cleaning

```sh
task labkit:clean
```

Cleanup removes `tools/labkit/out/labkit`. Manually installed copies are
independent of the build and cleanup tasks.

Keep private credentials in the ignored `secrets/` directory at the repository root.
