# syntax=docker/dockerfile:1
#
# Build the Linux amd64 Labkit AppImage. The build context is limited to
# tools/labkit/ so operator secrets elsewhere in the repository can never be
# copied into the image.
#
# The launcher is compiled for musl inside a digest-pinned Alpine builder.
# Assembly runs on a digest-pinned Debian/glibc image so appimagetool (a
# glibc AppImage) can run. Every downloaded input is pinned in
# tools.lock.yaml and verified before use.

ARG RUST_IMAGE=rust:1.99-alpine@sha256:44819b27be4c97b0e4d7203bd2e02c4820f97700211b6a37fb4c246a2de59383

FROM ${RUST_IMAGE} AS launcher
WORKDIR /src
COPY Cargo.toml Cargo.lock ./
COPY src ./src
RUN cargo build --release --locked

FROM python:3.13-slim-bookworm@sha256:e7eb637a371cde6969075753238611dfda78dc9eeea4b5790708ebf4f1addee7 AS assemble
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates file \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /build
COPY tools.lock.yaml build.py labkit.desktop labkit.png LICENSE ./
COPY --from=launcher /src/target/release/labkit ./AppRun
RUN python3 build.py
CMD ["true"]

# Final stage carries only the assembled image, which the Taskfile extracts
# into a staging directory on the destination filesystem.
FROM assemble AS export
