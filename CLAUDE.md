# my-factory

The home project of a software factory for Claude Code. `/factory`
interviews the user about a feature for a repository in `github/`, takes it
through spec, build, gate, review and approval, and leaves a working
`factory/<feature>` branch for the user to review. See
`README.md`.

This file is about the factory itself. Inside a job's worktree or a repository
in `github/`, follow that repository's own instructions instead.

- `.claude/skills/factory/SKILL.md`: the orchestrator loop.
- `.claude/agents/`: `spec-writer`, `builder`, `reviewer`, `approver`.
- `factory/checks.py`: the gate. `factory/checks.json`: its configuration.
- `factory/dashboard.html`: the live board of `factory/jobs/`.
- `github/`: the working repositories. Gitignored; each has its own git history.
- `tests/`: tests for the gate.

## Commands

- Setup: none. Python 3 standard library only.
- Test: `python3 -m unittest discover -s tests`
