#!/usr/bin/env python3
"""Tests for the Labkit build lock and verification logic.

Run on the host with ``python3 -m unittest`` (see task labkit:test) or inside
the builder image. These tests never need the network: corrupt and valid
artifacts are pre-seeded in a temporary cache.
"""

from __future__ import annotations

import hashlib
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

_spec = importlib.util.spec_from_file_location("labkit_build", ROOT / "build.py")
assert _spec and _spec.loader
labkit_build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(labkit_build)


class LockTests(unittest.TestCase):
    def test_lock_describes_the_four_bundled_tools(self):
        lock = labkit_build.load_lock(ROOT / "tools.lock.yaml")
        names = set()
        for name, entry in lock["tools"].items():
            if entry["kind"] == "binary":
                names.add(entry.get("binary", name))
            else:
                names.update(entry["members"])
        self.assertEqual(names, {"sops", "age", "age-keygen", "uv"})

    def test_lock_pins_packaging_and_licenses(self):
        lock = labkit_build.load_lock(ROOT / "tools.lock.yaml")
        self.assertEqual(set(lock["packaging"]), {"appimagetool", "runtime"})
        self.assertIn("sops", lock["licenses"])
        for entry in lock["packaging"].values():
            self.assertRegex(entry["sha256"], r"^[0-9a-f]{64}$")

    def test_dockerfile_pins_base_images_by_digest(self):
        text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
        self.assertGreaterEqual(text.count("@sha256:"), 2)


class VerificationTests(unittest.TestCase):
    def test_corrupt_input_fails_before_extraction_and_names_artifact(self):
        lock_path = ROOT / "tools.lock.yaml"
        lock = labkit_build.load_lock(lock_path)
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            cache = base / "cache"
            cache.mkdir()
            # Seed a corrupt download for sops; no other network is touched
            # because verification fails on the first artifact.
            name = lock["tools"]["sops"]["url"].rsplit("/", 1)[-1]
            (cache / name).write_bytes(b"corrupt")

            appdir = base / "AppDir"
            with self.assertRaises(labkit_build.VerificationError) as caught:
                labkit_build.assemble(
                    lock_path=lock_path,
                    cache=cache,
                    appdir=appdir,
                    output=base / "out/labkit",
                )

            message = str(caught.exception)
            self.assertIn("sops", message)
            self.assertIn("sha256", message)
            # Verification happened before any extraction.
            self.assertFalse(appdir.exists())

    def test_valid_cached_input_passes_verification(self):
        payload = b"pinned payload"
        digest = hashlib.sha256(payload).hexdigest()
        lock = {
            "tools": {
                "sops": {
                    "url": "https://example.invalid/sops",
                    "sha256": digest,
                    "kind": "binary",
                    "binary": "sops",
                }
            }
        }
        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary) / "cache"
            cache.mkdir()
            (cache / "sops").write_bytes(payload)
            resolved = labkit_build.resolve_inputs(lock, cache)
            self.assertEqual(resolved["tools"]["sops"]["path"], cache / "sops")

    def test_wrong_sha256_reports_both_digests(self):
        with tempfile.TemporaryDirectory() as temporary:
            artifact = Path(temporary) / "artifact"
            artifact.write_bytes(b"payload")
            with self.assertRaises(labkit_build.VerificationError) as caught:
                labkit_build.verify_file("age", artifact, "0" * 64)
            self.assertIn("age", str(caught.exception))
            self.assertIn(hashlib.sha256(b"payload").hexdigest(), str(caught.exception))


if __name__ == "__main__":
    unittest.main()
