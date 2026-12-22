# my-factory

A team of Claude Code agents that turns a feature idea into a working, reviewed
branch.

## The idea

You decide what to build and review the result. The agents do the work in between,
each with one job:

```mermaid
flowchart LR
    You([Your idea]) --> Interview
    Interview --> Spec[Spec writer]
    Spec --> Builder
    subgraph Loop["Max 3 rounds"]
        Builder --> Gate["Gate<br/>Gradle, Sonar, Snyk"]
        Gate -- FAIL --> Builder
        Gate -- PASS --> Reviewer
        Reviewer -- CHANGES --> Builder
    end
    Reviewer -- PASS --> Approver
    Loop -- rounds used up --> Help([Needs your help])
    Approver --> Review([Your review])
    Review -- feedback, 3 new rounds --> Builder
```

The gate is a plain script, not an agent, so nobody can talk their way past it. The
idea is three checks: Gradle for the build and tests, Sonar for code quality and Snyk
for security. Gradle runs today; Sonar and Snyk are next.

## How it helps you

- **Agree before any code is written.** The interview asks about behaviour, edge
  cases and failures, with options to select. Nothing is built until you confirm
  the plan.
- **Review work that already builds.** The build and tests pass, and a separate
  agent has looked for bugs, security problems and weak tests.
- **Keep working meanwhile.** Each job has its own branch and folder, so your
  checkout is never touched and several jobs can run at once.
- **See why, not only what.** Every job keeps its interview, spec, reviews and
  decision as Markdown files.
- **Stay in control.** Nothing is pushed or merged, and no PR is opened. You can
  send a job back as often as you like.

## How to use it

You need Claude Code, git, Python 3 and a JDK, plus Docker if your tests use
Testcontainers.

**1. Add a repository.** It needs a Gradle wrapper and a `main` branch on GitHub.

```bash
git clone <repo-url> github/<repo>
```

**2. Start a job.** Open Claude Code in my-factory, not inside `github/`:

```
/factory                         start a feature; it asks for the details
/factory <repo> <feature>        the same, with both given up front
/factory rework <job-id> <note>  send a job back with your feedback
/factory approve <job-id>        accept a job that the approver escalated
```

**3. Follow it on the dashboard.** Run this, then open
<http://localhost:8000/dashboard.html>:

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory factory
```

**4. Review the branch.** Open `.worktrees/<job-id>` in your IDE. To change
something, see [Give feedback](#give-feedback). When you are happy, push or merge
`factory/<feature>` yourself, then clean up:

```bash
git -C github/<repo> worktree remove ../../.worktrees/<job-id>
```

## Give feedback

| Job status | What to type |
| --- | --- |
| Ready to review | Your feedback in plain words, in the same session |
| Needs you, and you want changes | `/factory rework <job-id> <what to change>` |
| Needs you, and you accept it as it is | `/factory approve <job-id>` |

`/factory rework` also works for a job that is ready to review, for example from a
new session:

```
/factory rework 001-stock-endpoint
1. StockController: return 404 when the item does not exist.
2. README: document the timeout setting.
```

Your note is saved word for word and wins over the spec and earlier reviews. The
builder adds commits to the same branch, then the gate, reviewer and approver run
again, with up to three new rounds each time.

- Send all your points in one message. Each message starts a full run.
- Say what should happen, not only what is wrong.
- Questions don't start a round, so ask about the code first if something is unclear.
- Commit your own edits in the worktree before you send feedback.
- `/factory approve` overrides the reviewer or the approver, never a failed gate.

## Change how it works

| File | What it controls |
| --- | --- |
| `.claude/skills/factory/SKILL.md` | The loop, the interview and the round limit |
| `.claude/agents/` | What each agent does and which model it uses |
| `factory/checks.json` | The build command, its timeout and the base branch |
