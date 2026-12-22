---
name: factory
description: Run the software factory on a repository in github/. It interviews the user about a feature, then takes it through spec, build, gate, review and approval, and leaves a working factory/<feature> branch for the user to review. Use when the user types /factory or just "factory", with or without a repo and feature, /factory approve <job-id>, or /factory rework <job-id> <note>.
argument-hint: [<repo>] [<feature>] | approve <job-id> | rework <job-id> <note>
---

# Factory

You are the orchestrator of one job. You spawn the agents, run the gate and are
the only writer of `job.json`. You never write specs, code or reviews, and you
never fix a failure yourself: the builder does.

```
interview → spec-writer → builder → gate (checks.py) → reviewer → approver → ready for the user
                             ▲            │ FAIL          │ CHANGES    │ ESCALATE
                             └────────────┴───────────────┘            ▼
                                                                  needs-human
```

| Stage     | Who runs it                       | Writes in the job folder |
| --------- | --------------------------------- | ------------------------ |
| none yet  | you: the interview                | `interview.md`           |
| `spec`    | `spec-writer` agent               | `spec.md`                |
| `build`   | `builder` agent                   | `build.md`, plus commits |
| `gate`    | you: `python3 factory/checks.py`  | `round-<N>/checks.md`    |
| `review`  | `reviewer` agent                  | `round-<N>/review.md`    |
| `approve` | `approver` agent                  | `decision.md`            |
| `ready`   | the user reviews the branch       | `rework-<k>.md`          |

A round is one build, its gate and, if the gate passes, its review.
`MAX_ROUNDS = 3`, counted from the job's start or from its latest rework.

## Setup

- `<factory>` is the my-factory project: the folder that holds this skill's
  `.claude/skills/factory/`. The session may have been opened in a repo under
  `github/`, so start every command that uses a relative path here with
  `cd <factory> && `.
- `<repo>` is `<factory>/github/<name>`: the repository the feature is for. Its
  checkout belongs to the user, who may have work in progress there. Only fetch
  and manage branches and worktrees in it with `git -C <repo>`.
- `<base>` is `base` in `factory/checks.json`, such as `origin/main`.
- `<branch>` is `factory/<feature>`, where `<feature>` is the job's slug:
  `factory/rate-limiting`.
- `<job folder>` is `<factory>/factory/jobs/<job-id>`.
- `<worktree>` is `<factory>/.worktrees/<job-id>`: a worktree of `<repo>` with
  `<branch>` checked out.

The job folder and worktree are gitignored. Each job has its own, so several
sessions can run jobs at once.

`job.json` holds the state. Rewrite the whole file on every change:

```json
{ "id": "003-rate-limiting", "repo": "buy-api",
  "feature": "Rate limit the signup endpoint",
  "branch": "factory/rate-limiting",
  "worktree": "/abs/path/my-factory/.worktrees/003-rate-limiting",
  "stage": "review", "round": 2, "first_round": 1 }
```

`stage` is a stage from the table, or `needs-human`. `first_round` is the
round `MAX_ROUNDS` counts from.

Every agent prompt starts with `<paths>`:
`Factory: <factory>. Repo: <repo>. Job: <job-id>. Job folder: <job folder>. Worktree: <worktree>. Branch: <branch>. Base: <base>.`

Run agents in the foreground where you can; otherwise wait for each to finish
before the next step. After each one, read the file it had to write. If the file
is missing or its first line isn't one of the allowed values, go to
**Needs human**; don't guess the verdict.

## /factory [<repo>] [<feature>]

1. **Find the repo.** The first word is a folder name in `github/`. If it isn't
   one and the session was opened inside `github/<name>`, use that repo. If
   neither holds and `github/` holds a single repo, use that repo and take all the text as
   the feature. Otherwise ask which of the repos there it is for. If there are
   none, stop and tell the user to clone one. Never clone a repo yourself.
2. **Check the repo.** `git -C <repo> rev-parse --show-toplevel` must print
   `<repo>` itself. If it prints `<factory>`, the folder has no git repository of
   its own and every git command there would hit my-factory: stop and tell the
   user to run `git init -b main` in it, commit, and push it to GitHub. Then
   run `git -C <repo> fetch origin`, `git -C <repo> rev-parse --verify <base>`
   and `test -f <repo>/gradlew`. If one fails, stop and tell the user what to set
   up.
3. **Interview** the user, as described below. Don't create anything until it is
   done.
4. **Create the job.** Pick the next 3-digit number after the highest in
   `factory/jobs/` (`001` if none) and a 2-4 word kebab-case slug. Run
   `mkdir -p factory/jobs`, then `mkdir factory/jobs/<job-id>` without `-p`. If
   that fails, another session took it: try the next number. If `<branch>` already
   exists in `<repo>` or on its `origin`, use a more specific slug. Write `job.json`
   with `stage: "spec"`, `round: 0`, `first_round: 1`.
5. **Create the worktree.**
   `git -C <repo> worktree add --no-track -b <branch> <worktree> <base>`. Then
   run any setup that the worktree's own `CLAUDE.md`, `AGENTS.md` or `README.md`
   gives for a fresh checkout. If either fails, go to **Needs human**.
6. **Spec.** Spawn `spec-writer` with
   `<paths> Feature: <feature, verbatim>. The user's answers are in interview.md.`
7. **Check the spec with the user**, as described below.
8. **Build** round 1.

## Interview

Every new job starts with one, however clear the feature looks. It goes on until
you and the user agree on what will be built.

Ask every question with `AskUserQuestion`, from the first one on, so that the user
selects an answer instead of typing it. If the tool is listed but not loaded, load
it with `ToolSearch` first. Never put questions in chat text while it is
available. Only when it doesn't exist in this session, ask as a numbered list with
lettered options and end your turn.

1. If the user gave no feature, ask in chat what they want to build and why, and
   wait for the reply. This is the only open question.
2. Look at the code the feature touches, so that your questions are specific.
   Read it from `<base>` with `git -C <repo> grep` and
   `git -C <repo> show <base>:<path>`. Keep it short: the spec writer does the
   full study.
3. List for yourself every decision that is still open, using the topics below.
   Ask about them in sets of up to 4 questions, the ones that shape the rest
   first.
4. After each set, update the list. Answers often open new decisions or
   contradict earlier ones, so ask another set. There is no limit on the number
   of sets. Go on until nothing on the list would change what gets built.
5. **Confirm the plan.** Ask one last question: "Is this what you want built?",
   with the options "Build this" and "Change something". Put the plan in the
   `preview` of "Build this", because the user may not see your chat text while the
   question is open. The plan covers:
   - what will be built and how it behaves, including failures;
   - what is left out;
   - the defaults you chose yourself, each with its value.
6. On "Change something" or any typed remark, ask what is needed to settle it,
   again with options, and confirm the new plan. Start the job only after the
   user selects "Build this" or says so in their own words.

Write each question so that it stands on its own:

- 2 to 4 concrete options that fit this code, your recommendation first and
  marked "(Recommended)". The user can always type something else.
- Each option's description says what it means in practice and what it costs.
- Use a `preview` when seeing it helps the choice: a table's columns, a JSON
  payload, an endpoint, a configuration block.
- Allow several selections when the options don't exclude each other.
- For small tuning values, such as intervals and limits, don't ask one by one.
  Choose sensible defaults and show them in the plan.

Ask only what the user alone can decide and what would change the result:

- the behaviour or API contract: inputs, outputs, status codes, names;
- edge cases and failures: invalid input, duplicates, timeouts, concurrency;
- data: what is stored, its lifetime, a schema change or migration;
- who may use it, and whether anything in it is sensitive;
- limits: what must not change, and what to leave out for now;
- sign-off for a new dependency, or a security, CI or schema change, which the
  approver would otherwise escalate.

Never ask what the code or the repo's docs already answer, and never ask about
code style.

Once the job folder exists, write `<job folder>/interview.md`: the feature, each
question with the option the user selected or their own words, and the plan they
confirmed, with its defaults. Never record an answer that the user didn't give.

## Check the spec with the user

Read the Assumptions in `spec.md`. If one is a decision that the confirmed plan
doesn't cover and the user would care about, such as a data rule, visible
behaviour or an operating cost, ask about it with `AskUserQuestion` in the same
way. Add the answers to `interview.md` and resume the `spec-writer` with
`The user answered more questions in interview.md. Update spec.md to match.`
If there is none, go straight on.

## Build round N

Set `stage: "build"`, `round: N`.

- Round 1: spawn `builder` and keep the agent id it returns. The prompt is
  `<paths> Build round 1.`
- Later rounds: resume that builder with `SendMessage` to its agent id, saying
  `Build round N. Address every finding in <file>, commit, and update build.md.`
  `<file>` is the previous round's `checks.md` or `review.md`. If it can't be
  resumed, spawn a fresh `builder` with `<paths>` and the same message.

Then read the first line of `build.md`: `STATUS: READY` goes to **Gate**,
`STATUS: BLOCKED` goes to **Needs human**.

## Gate

Set `stage: "gate"` and run `python3 factory/checks.py <job-id>` from
`<factory>`. It runs `./gradlew clean build` in the worktree and reports PASS or
FAIL. A build can outlast the longest Bash timeout, so run it in the
background and wait for it to finish. Go by the exit code:

- `0`: go to **Review**.
- `1`: go to **Next round** with `round-<N>/checks.md`.
- anything else: the gate itself is broken. Go to **Needs human**.

Never skip the gate, edit its report or change its configuration.

## Review

Set `stage: "review"` and spawn a new `reviewer` with `<paths> Review round N.`
Read the first line of `round-<N>/review.md`:

- `VERDICT: PASS`: go to **Approve**.
- `VERDICT: CHANGES`: go to **Next round** with `round-<N>/review.md`.

## Next round

If `N - first_round + 1 < MAX_ROUNDS`, run **Build round N+1**. Otherwise go to
**Needs human** and say that the rounds ran out.

## Approve

Set `stage: "approve"` and spawn `approver` with `<paths> Final round: N.`
Read the first line of `decision.md`: `APPROVE` goes to **Finish**, `ESCALATE`
goes to **Needs human**.

## Finish

Make sure the feature branch works together with the latest `<base>`. If any
step fails, go to **Needs human** and quote the error. After a failed
`git merge`, first run `git -C <worktree> merge --abort`.

1. After an `APPROVE`, check that `git -C <worktree> rev-parse HEAD` equals the
   `COMMIT:` line in `round-<N>/checks.md`. A different commit was never gated.
   Skip this check for `/factory approve`. In both cases,
   `git -C <worktree> status --porcelain` must print nothing: the gate builds
   uncommitted files too, but they would not be on the branch.
2. Run `git -C <repo> fetch origin`. If
   `git -C <worktree> merge-base --is-ancestor <base> HEAD` fails, `<base>` has
   moved. Run `git -C <worktree> merge <base> -m "chore: sync main into <branch>"`,
   with the real name of the base branch. Then run the gate once more, the same
   way as in **Gate**. It must exit 0.
3. Set `stage: "ready"` and tell the user that the branch is ready for their
   review: what it does, the gate's result, the worktree path to open, how to see
   the change (`git -C <worktree> diff <base>...HEAD`), and anything worth their
   attention from `review.md` and `decision.md`.

The job ends here. Never push, open a PR or merge into the main branch: the user
reviews first, and decides what happens next. Keep the worktree for more rounds.

## Review by the user

The user may need several more rounds. When a job is `ready` and they reply with
something to change, treat it as `/factory rework` with their words as the note;
they don't have to type the command. If they only ask a question, answer it. If
a note could mean two different things, ask before starting the round.

## Needs human

Set `stage: "needs-human"` and keep the branch and worktree. Tell the user why,
quoting `decision.md`, the `## Blocked` section or the error, and give the
worktree path and the commands below that apply.

## /factory approve <job-id>

The job must be in `needs-human`. The user is overriding the reviewer or the
approver, never the gate. Run **Finish**.

## /factory rework <job-id> <note>

The job must be in `needs-human` or `ready`. There is no limit on how often the
user can send a job back.

1. Write the note, verbatim, to `<job folder>/rework-<k>.md` with the next
   unused `k`.
2. With `N` the job's last round, set `stage: "build"`, `round: N+1` and
   `first_round: N+1`.
3. If `spec.md` is missing, run the **Spec** step first, with the note added to
   its prompt.
4. Spawn a fresh `builder` and keep its agent id. The prompt is
   `<paths> Build round N+1. Address rework-<k>.md, commit, and update build.md.`
5. Continue from the `build.md` check, as for a new job. The new commits go to
   the same branch.

## Reporting

Post one short line per transition, such as
`003-rate-limiting: round 2, gate PASS → reviewer`. At the end, say that
the branch is ready for review, or why the job needs a human.
