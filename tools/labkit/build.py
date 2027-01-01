#!/usr/bin/env python3
"""Assemble the Labkit Type 2 AppImage from pinned, verified inputs.

Every download is checked against the SHA-256 digest recorded in
``tools.lock.yaml`` before anything is unpacked, executed or copied into the
bundle. A mismatch raises :class:`VerificationError`, names the offending
artifact and aborts before the AppDir is created, so a previously built image
is never replaced by damage from a bad input.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_LOCK = ROOT / "tools.lock.yaml"
DEFAULT_CACHE = Path(os.environ.get("LABKIT_CACHE", "/build/cache"))
DEFAULT_APPDIR = Path(os.environ.get("LABKIT_APPDIR", "/build/AppDir"))
DEFAULT_OUTPUT = Path(os.environ.get("LABKIT_OUTPUT", "/build/out/labkit"))

USER_AGENT = "labkit-build/1"


class VerificationError(Exception):
    """Raised when an input does not match its pinned digest or structure."""


# --------------------------------------------------------------------------
# Lock file parsing
# --------------------------------------------------------------------------
# tools.lock.yaml deliberately uses a small, map-only subset of YAML so the
# build has no third-party parser dependency. It supports nested mappings via
# indentation, scalar values, quoted strings and ``#`` comments.


def _strip_comment(line: str) -> str:
    out = []
    for index, character in enumerate(line):
        if character == "#" and (index == 0 or line[index - 1] in " \t"):
            break
        out.append(character)
    return "".join(out)


def _parse_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def load_lock(path: Path) -> dict:
    root: dict = {}
    stack = [(-1, root)]
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = _strip_comment(raw).rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        content = line.strip()
        key, separator, value = content.partition(":")
        if not separator:
            raise VerificationError(f"{path}:{lineno}: expected 'key: value'")
        if not key.strip():
            raise VerificationError(f"{path}:{lineno}: missing key")
        while stack and indent <= stack[-1][0]:
            stack.pop()
        if not stack:
            raise VerificationError(f"{path}:{lineno}: invalid indentation")
        parent = stack[-1][1]
        if value.strip() == "":
            child: dict = {}
            parent[key.strip()] = child
            stack.append((indent, child))
        else:
            parent[key.strip()] = _parse_scalar(value)
    return root


# --------------------------------------------------------------------------
# Download and verification
# --------------------------------------------------------------------------


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_file(artifact: str, path: Path, expected: str) -> None:
    actual = sha256_file(path)
    if actual != expected:
        raise VerificationError(
            f"artifact '{artifact}': sha256 mismatch: "
            f"expected {expected}, got {actual}"
        )


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    temporary = destination.with_name(destination.name + ".part")
    with urllib.request.urlopen(request, timeout=600) as response:
        with temporary.open("wb") as handle:
            shutil.copyfileobj(response, handle)
    os.replace(temporary, destination)


def fetch(artifact: str, url: str, expected: str, cache: Path) -> Path:
    """Return a verified local copy of ``url``, downloading it if needed."""
    name = url.rsplit("/", 1)[-1] or artifact
    cached = cache / name
    if not cached.exists():
        download(url, cached)
    verify_file(artifact, cached, expected)
    return cached


def resolve_inputs(lock: dict, cache: Path) -> dict:
    """Download and verify every pinned input before any extraction."""
    resolved: dict = {"tools": {}, "packaging": {}, "licenses": {}}
    for section in resolved:
        for name, entry in lock.get(section, {}).items():
            for required in ("url", "sha256"):
                if required not in entry:
                    raise VerificationError(f"'{name}': missing '{required}' in lock")
            path = fetch(name, entry["url"], entry["sha256"], cache)
            resolved[section][name] = {**entry, "path": path}
    return resolved


# --------------------------------------------------------------------------
# AppDir assembly
# --------------------------------------------------------------------------


def _extract_tar_member(archive: Path, member: str, destination: Path) -> None:
    with tarfile.open(archive, "r:gz") as tar:
        try:
            source = tar.extractfile(member)
        except KeyError:
            raise VerificationError(
                f"archive '{archive.name}' is missing member '{member}'"
            ) from None
        if source is None:
            raise VerificationError(
                f"archive '{archive.name}' member '{member}' is not a file"
            )
        destination.parent.mkdir(parents=True, exist_ok=True)
        with source, destination.open("wb") as handle:
            shutil.copyfileobj(source, handle)


def _install(entry: dict, name: str, appdir: Path) -> None:
    destination = appdir / "usr/bin"
    destination.mkdir(parents=True, exist_ok=True)
    kind = entry.get("kind")
    if kind == "binary":
        binary = entry.get("binary", name)
        shutil.copyfile(entry["path"], destination / binary)
        (destination / binary).chmod(0o755)
        return
    if kind == "tar.gz":
        members = entry.get("members")
        if not members:
            raise VerificationError(f"'{name}': tar.gz entry has no members")
        for tool, member in members.items():
            target = destination / tool
            _extract_tar_member(entry["path"], member, target)
            target.chmod(0o755)
        return
    raise VerificationError(f"'{name}': unsupported kind '{kind}'")


def _age_licenses(resolved: dict, licenses_dir: Path) -> None:
    age = resolved["tools"].get("age")
    if not age:
        return
    for destination_name, member in age.get("license_members", {}).items():
        target = licenses_dir / destination_name
        _extract_tar_member(age["path"], member, target)
        target.chmod(0o644)


def build_appdir(resolved: dict, appdir: Path, root: Path = ROOT) -> Path:
    if appdir.exists():
        shutil.rmtree(appdir)
    licenses_dir = appdir / "usr/share/doc/labkit/licenses"
    licenses_dir.mkdir(parents=True)

    for name, entry in resolved["tools"].items():
        _install(entry, name, appdir)

    for entry in resolved["licenses"].values():
        destination = licenses_dir / entry.get("dest", "LICENSE")
        shutil.copyfile(entry["path"], destination)
        destination.chmod(0o644)
    _age_licenses(resolved, licenses_dir)

    launcher_license = root / "LICENSE"
    if launcher_license.exists():
        shutil.copyfile(launcher_license, licenses_dir / "labkit-LICENSE")

    shutil.copyfile(root / "AppRun", appdir / "AppRun")
    (appdir / "AppRun").chmod(0o755)
    shutil.copyfile(root / "labkit.desktop", appdir / "labkit.desktop")
    shutil.copyfile(root / "labkit.png", appdir / "labkit.png")
    os.symlink("labkit.png", appdir / ".DirIcon")

    # Make directories world-traversable regardless of the builder umask.
    for path in (appdir, *appdir.rglob("*")):
        if path.is_dir():
            path.chmod(0o755)
    return appdir


# --------------------------------------------------------------------------
# AppImage packaging
# --------------------------------------------------------------------------


def package_image(resolved: dict, appdir: Path, output: Path) -> Path:
    appimagetool = resolved["packaging"]["appimagetool"]["path"]
    runtime = resolved["packaging"]["runtime"]["path"]
    appimagetool.chmod(0o755)

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="labkit-appimagetool-") as work:
        subprocess.run(
            [str(appimagetool), "--appimage-extract"],
            cwd=work,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        tool = Path(work) / "squashfs-root/AppRun"
        environment = dict(os.environ, ARCH="x86_64")
        subprocess.run(
            [
                str(tool),
                "--no-appstream",
                # zstd matches the pinned Type 2 runtime and the bundled
                # mksquashfs; pin it explicitly rather than relying on a
                # default that could change upstream.
                "--comp",
                "zstd",
                "--runtime-file",
                str(runtime),
                str(appdir),
                str(output),
            ],
            cwd=work,
            check=True,
            env=environment,
        )
    output.chmod(0o755)
    return output


def assemble(
    lock_path: Path = DEFAULT_LOCK,
    cache: Path = DEFAULT_CACHE,
    appdir: Path = DEFAULT_APPDIR,
    output: Path = DEFAULT_OUTPUT,
    root: Path = ROOT,
) -> Path:
    lock = load_lock(lock_path)
    # Verification happens in full before build_appdir creates any output.
    resolved = resolve_inputs(lock, cache)
    build_appdir(resolved, appdir, root)
    return package_image(resolved, appdir, output)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lock", type=Path, default=DEFAULT_LOCK)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--appdir", type=Path, default=DEFAULT_APPDIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help="directory holding AppRun, labkit.desktop and labkit.png",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="download and verify every pinned input, then stop",
    )
    args = parser.parse_args(argv)

    try:
        lock = load_lock(args.lock)
        resolved = resolve_inputs(lock, args.cache)
        if args.verify_only:
            print("verified all pinned inputs")
            return 0
        build_appdir(resolved, args.appdir, args.root)
        output = package_image(resolved, args.appdir, args.output)
    except VerificationError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
