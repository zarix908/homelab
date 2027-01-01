import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

TOOLKIT = Path(__file__).resolve().parents[1]


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.bin = self.root / ".bin"
        self.bin.mkdir()
        toolkit = self.root / "tools/labkit"
        toolkit.mkdir(parents=True)
        for name in ("Taskfile.yml", "build.py", "tools.lock.yaml"):
            shutil.copy(TOOLKIT / name, toolkit)
        self.taskfile = toolkit / "Taskfile.yml"
        self.out = toolkit / "out"
        self.out.mkdir()
        self.image = self.out / "labkit"

    def task(self, name):
        return subprocess.run(
            ["task", "--taskfile", str(self.taskfile), name],
            text=True, capture_output=True, cwd=self.root,
            env=dict(os.environ, DOCKER_HOST="unix:///nonexistent"),
        )

    def test_cleanup_preserves_manual_installation(self):
        installed = self.bin / "labkit"
        installed.write_bytes(b"manually installed")
        self.image.write_bytes(b"built image")
        unrelated = self.out / "other"
        unrelated.write_text("unrelated")
        for _ in range(2):
            self.assertEqual(self.task("clean").returncode, 0)
        self.assertFalse(self.image.exists())
        self.assertEqual(installed.read_bytes(), b"manually installed")
        self.assertEqual(unrelated.read_text(), "unrelated")

    def test_version_output_does_not_hide_failure(self):
        version = next(line.split('"')[1] for line in
                       (TOOLKIT / "tools.lock.yaml").read_text().splitlines()
                       if line.strip().startswith("version:"))
        self.image.write_text(f"#!/bin/sh\necho sops {version}\nexit 42\n")
        self.image.chmod(0o755)
        result = self.task("e2e")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("sops --version failed", result.stderr)
