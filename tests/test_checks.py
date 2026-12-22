import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CHECKS_SCRIPT = Path(__file__).resolve().parents[1] / "factory" / "checks.py"
JOB_ID = "001-greeting"


class ChecksTest(unittest.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.root = Path(temp_dir.name)
        self.worktree = self.root / "worktree"
        self.job_dir = self.root / "factory" / "jobs" / JOB_ID
        self.report = self.job_dir / "round-1" / "checks.md"
        self.worktree.mkdir()
        self.job_dir.mkdir(parents=True)
        shutil.copy(CHECKS_SCRIPT, self.root / "factory" / "checks.py")
        config = {"command": "./gradlew clean build", "timeout_seconds": 5}
        (self.root / "factory" / "checks.json").write_text(json.dumps(config))
        job = {"worktree": str(self.worktree), "round": 1}
        (self.job_dir / "job.json").write_text(json.dumps(job))
        self.git("init", "-q", "-b", "main")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com",
                 "commit", "-q", "--allow-empty", "-m", "chore: init")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.worktree, check=True, capture_output=True)

    def write_gradlew(self, body):
        gradlew = self.worktree / "gradlew"
        gradlew.write_text(f"#!/bin/sh\n{body}\n")
        gradlew.chmod(0o755)

    def run_gate(self):
        return subprocess.run(
            [sys.executable, str(self.root / "factory" / "checks.py"), JOB_ID],
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_passes_when_the_build_passes(self):
        self.write_gradlew('test "$*" = "clean build"')
        result = self.run_gate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(self.report.read_text(), r"\AGATE: PASS\nCOMMIT: [0-9a-f]{40}\n")

    def test_fails_with_the_build_output_when_the_build_fails(self):
        self.write_gradlew("echo 'GreetingTest > greets() FAILED'; exit 1")
        result = self.run_gate()
        self.assertEqual(result.returncode, 1)
        self.assertTrue(self.report.read_text().startswith("GATE: FAIL\n"))
        self.assertIn("    GreetingTest > greets() FAILED", self.report.read_text())

    def test_fails_when_the_build_times_out(self):
        self.write_gradlew("exec sleep 20")
        result = self.run_gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("timed out after 5s", result.stdout)

    def test_reports_an_error_when_the_gate_cannot_run(self):
        result = self.run_gate()
        self.assertEqual(result.returncode, 2)
        self.assertIn("GATE: ERROR", result.stderr)
        self.assertFalse(self.report.exists())


if __name__ == "__main__":
    unittest.main()
