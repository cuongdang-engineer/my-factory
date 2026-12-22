#!/usr/bin/env python3
import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

FACTORY_DIR = Path(__file__).resolve().parent
OUTPUT_TAIL_LINES = 80


def run_build(command, worktree, timeout, log_path):
    with log_path.open("w") as log:
        try:
            build = subprocess.run(
                shlex.split(command),
                cwd=worktree,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return False, f"timed out after {timeout}s"
    return build.returncode == 0, f"exited {build.returncode}"


def run_gate(job_id):
    config = json.loads((FACTORY_DIR / "checks.json").read_text())
    job_dir = FACTORY_DIR / "jobs" / job_id
    job = json.loads((job_dir / "job.json").read_text())
    round_dir = job_dir / f"round-{job['round']}"
    round_dir.mkdir(exist_ok=True)
    log_path = round_dir / "checks.log"

    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=job["worktree"], text=True
    ).strip()
    passed, outcome = run_build(
        config["command"], job["worktree"], config["timeout_seconds"], log_path
    )

    status = "PASS" if passed else "FAIL"
    report = f"GATE: {status}\nCOMMIT: {commit}\n\n`{config['command']}` {outcome}\n"
    if not passed:
        tail = log_path.read_text(errors="replace").splitlines()[-OUTPUT_TAIL_LINES:]
        report += "\n" + "\n".join(f"    {line}" for line in tail) + "\n"
    (round_dir / "checks.md").write_text(report)
    print(report, end="")
    return passed


def main():
    parser = argparse.ArgumentParser(description="Run a job's Gradle build and report PASS or FAIL.")
    parser.add_argument("job_id")
    job_id = parser.parse_args().job_id
    try:
        passed = run_gate(job_id)
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as error:
        print(f"GATE: ERROR\n{error!r}", file=sys.stderr)
        return 2
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
