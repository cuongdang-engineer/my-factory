# my-factory

A team of Claude Code agents that takes a feature from idea to a working
branch that is ready for your review.
This is the home project: the repositories it works on live in `github/`.

```mermaid
flowchart LR
    Feature --> Interview --> Spec[Spec writer]
    Spec --> Builder
    Builder --> Gate["Gate (checks.py)<br/>gradlew clean build"]
    Gate -- FAIL --> Builder
    Gate -- PASS --> Reviewer
    Reviewer -- CHANGES --> Builder
    Reviewer -- PASS --> Approver
    Approver -- APPROVE --> Review[Your review]
    Review -- rework --> Builder
    Approver -- ESCALATE --> Human[Needs human]
```

## Add a repository

Clone it into `github/`:

```bash
git clone git@github.com:cuongdang-engineer/common-lib.git github/common-lib
```

It needs a Gradle wrapper (`gradlew`), at least one test and a `main` branch on
GitHub. It must be a git repository of its own: a new project from Spring
Initializr needs `git init -b main`, a commit and a push first. my-factory
ignores everything in `github/`.

## Commands

Open Claude Code in my-factory itself, not in a folder under `github/`, where
`/factory` is not available. Then run:

```
/factory                         start a feature: it asks for the repo and the idea
/factory <repo> <feature>        the same, with both given up front
/factory approve <job-id>        accept an escalated job and finish its branch
/factory rework <job-id> <note>  send a job back to the builder with your feedback
```

For example: `/factory common-lib Add a helper that masks email addresses in logs`.

The factory first interviews you about behaviour, edge cases and limits that the
code can't answer. You select from options, or type your own answer, and it keeps
asking until nothing important is open. Then it shows you the whole plan, and
nothing is built until you select **Build this**.

The plan is saved in `interview.md`, and the agents treat it as decided. The
factory comes back with another question only if writing the spec turns up a
decision that the plan didn't cover.

Each job works on a feature branch, `factory/<feature>`, that starts from
`origin/main`. The job ends when that branch builds, passes its tests and has been
reviewed and approved by the agents. Nothing is pushed, no PR is opened and
`main` is not changed.

A job stops and waits for you earlier when the approver escalates, the builder is
blocked, or three rounds were not enough.

## Your review

You don't need to switch branches: the feature branch is already checked out in the
job's worktree, `.worktrees/<job-id>`. Open that folder as a project in your IDE:

```bash
open -a "IntelliJ IDEA" .worktrees/<job-id>
```

Or look at the diff:

```bash
git -C .worktrees/<job-id> diff origin/main...HEAD
```

To run the build and the tests:

```bash
(cd .worktrees/<job-id> && ./gradlew clean build)
```

Don't edit files in the worktree while a round is running, because the builder
works in the same folder.

To see the code in `github/<repo>` instead, add `--detach`. A plain
`git switch factory/<feature>` fails there, because git allows a branch to be checked
out in only one folder at a time:

```bash
git -C github/<repo> switch --detach factory/<feature>
git -C github/<repo> switch main
```

The second command takes you back to `main`. The detached view stays on the same
commit after another round, until you run the first command again.

If something has to change, reply with your feedback in the same session, or run
`/factory rework <job-id> <note>` from any session. The builder, gate, reviewer
and approver then run again on the same branch, as many times as you need.

When you are happy with it, remove the worktree. The branch stays in
`github/<repo>`, and you can push or merge it as you like:

```bash
git -C github/<repo> worktree remove ../../.worktrees/<job-id>
```

## How it works

- The session that runs `/factory` is the orchestrator. The loop is in
  `.claude/skills/factory/SKILL.md`, and each agent is a file in
  `.claude/agents/`.
- The spec writer and the reviewer run on Opus, the builder and the approver on
  Sonnet. Change `model` in an agent's file to switch. The builder and the reviewer
  also use the `spring-boot-4-skills` plugin when it is installed.
- Agents hand work over through files in `factory/jobs/<job-id>/`:
  `interview.md`, `spec.md`, `build.md`, `round-N/checks.md`,
  `round-N/review.md` and `decision.md`.
- Each job has its own git worktree in `.worktrees/<job-id>`. Your checkout in
  `github/` is never touched, and several jobs can run at once, one per Claude
  Code session.

## The gate

`factory/checks.py <job-id>` runs `./gradlew clean build` in the job's worktree
and reports `GATE: PASS` or `GATE: FAIL`. The report is saved as
`round-N/checks.md` and the full build output as `round-N/checks.log`. If
`main` moved in the meantime, the job merges it in and the gate runs again.

It passes when Gradle does. It does not check that tests exist or that none was
disabled; the reviewer does that. Tests that use Testcontainers need Docker
running.

Settings in `factory/checks.json`, shared by all repositories:

| Setting           | Meaning                                                   |
| ----------------- | --------------------------------------------------------- |
| `base`            | Branch that jobs start from and raise PRs to              |
| `command`         | The build. `--no-build-cache` makes every test really run |
| `timeout_seconds` | Limit for the build                                       |

## Dashboard

From the my-factory root, run:

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory factory
```

Then open <http://localhost:8000/dashboard.html>. Each job is a card that moves
across the stages, with its gate and review results per round. Click a card to
read its files. The page refreshes every two seconds.

## Requirements

git 2.38 or later, Python 3.9 or later, Claude Code and a JDK for Gradle.

Based on the
[Software Factory for Claude Code](https://github.com/zazencodes/zazencodes-season-3/tree/main/src/software-factory-claude-code)
by ZazenCodes, with one reviewer instead of four and a scripted gate.
