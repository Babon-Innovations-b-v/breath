# CLAUDE.md

BREATH (Building Realistic, Editable, Anatomical Twins of Humans): one person from one photo, made whole: her own
body, face, strand hair and skin, her clothes sewn or carried onto her and draped, her shoes, rigged to walk, every
finish an open library surface. Public repository, MIT. Owner: `@JoeyKardolus`. SCORE
(`Babon-Innovations-b-v/score`) uses it as a pinned dependency for its people; MOTOR puts the bones and muscles under
her.

## Persona

Read [`.claude/soul.md`](.claude/soul.md) for voice, hard rules, and working rhythm. Match it.

## Workflow protocol — every conversation in this repo

**On the first user message in any conversation, invoke the [`grill`](.claude/skills/grill/) skill before generating
any response.** The flow is SCORE's: grill → [`to-prd`](.claude/skills/to-prd/) → code →
[`close`](.claude/skills/close/), with [`brain-dump`](.claude/skills/brain-dump/) for a page of thinking and
[`wayfinder`](.claude/skills/wayfinder/) for an effort too foggy for one session. A first message with `#N` or an issue
URL resumes that issue. Term definitions: [`CONTEXT.md`](CONTEXT.md); a new word goes there first.

**The harness is SCORE's.** Skills, the shared hooks, `.claude/settings.json`, `.claude/soul.md` and `.claude/index/`
are copied from SCORE and locked in `.claude/harness.lock` (the SCORE commit and each file's sha256).
`python3 .claude/scripts/harness-sync.py` brings SCORE's main in; an edit of a shared file made here is carried to
SCORE's main by the commit that makes it (the commit-msg hook), or refused and lands nowhere. A shared file names no
fact of this repository. This repository's own hooks live in `.claude/hooks/local/` (`hooks.json`, run by
`.claude/hooks/dispatch.py`); git runs `.claude/hooks/` (`core.hooksPath`).

### Bible chapter map

| Topic | Chapter ID |
|---|---|
| What BREATH is, its modules, what SCORE gives a run | `architecture/system-context` |
| Build, test and release; how SCORE pins BREATH; the move from SCORE | `build/release` |
| The loop, the module standard, the test rule | `workflow/loop`, `workflow/module-standard` |
| Glossary (canonical terms + `_Avoid_` aliases) | `CONTEXT.md` |

Per-area overlays: `<area>/CLAUDE.md` loads when files in its directory are touched; read the closest one.

## Agent tools

- **Summaries, not dumps.** A tool prints one summary line and writes detail to a file; `output_cap.py` saves any
  Bash output over 6,000 characters to a file and shows its head, tail and errors.
- **Never wait in the foreground.** Anything that takes minutes (a Newton drape, a Blender render, a cloud run, the full suite) runs with
  the Bash tool's `run_in_background`, or detached with one result line at the end; `wait_guard.py` blocks foreground
  sleeps and poll loops.
- **A sub-agent returns and is closed; it never waits (hard rule; owner, 2026-11-19: "sub agents getting stuck or just not being shut down when done").** A sub-agent runs what ends within a few minutes in the foreground and never ends its turn on its own background work (a `run_in_background` command or a Monitor): that keeps it open and idle until the work ends, often hours. Anything longer it starts detached (`setsid nohup <command> > <log> 2>&1 < /dev/null &`) and returns its final report with the pid, the log and the command that checks it; the coordinating session watches that with Monitor and gives the next step to a fresh agent. The session that started an agent stops it (TaskStop) the moment its final report arrives. `.claude/hooks/agent_close.py` gives every sub-agent this rule when it starts and tells the coordinating session which finished agents to close; it never blocks.
- **Code index**: the `index` MCP server (`search_graph`, `query_graph`, `search_code`); ask it before a repo-wide grep.

Fresh box: `bash .claude/scripts/bootstrap.sh` links Claude's memory folder, sets the repo's git hooks, and builds the
Python.

## Response Style

Concise. Bullets and short summaries; state results and decisions; an end-of-turn summary is one or two sentences.
Plans and reports for agents stay on the issue; the owner gets only the decisions he must make, in a few plain lines.

## Rules

- **Branch**: `main` only. No feature branches, no PRs. Durable authorization for every session: push directly to
  `origin/main` (from a worktree: `git push origin HEAD:main`). Leftover remote branches get deleted.
- **Public from the first commit.** Nothing from the owner's company or its business (code, names, clients, data, people),
  no secrets, keys, tokens, or cloud account and project ids, ever: not in code, docs, the paper or its comments.
- **No person's photo or data in git.** No photo, scan, measure or derived file of a real person (a patient, a study
  participant, anyone photographed) goes into this repository, its history or its issues. Public datasets are
  referenced by name and fetched under their own licence; a record names its sources by key, the files stay in the
  bucket.
- **Data lives in the bucket, never on a local disk (hard rule, owner 2026-11-19: "everything lives in the bucket
  instead of my local", "fix everywhere").** On every machine (his PC, a pod, a rented machine) datasets, inputs,
  results and models are read from and written to object storage; a local disk holds only tools, the OS, caches with
  a size cap and tmp files deleted when their job ends. A step writes where its caller says: SCORE's route puts a person's home
  in the bucket's store, not in a folder of this PC. An agent job's scratch
  is emptied after the job ends by the shared `disk_keep.py` hook, all but the paths its `tmp/KEEP` names.
  `docs/bible.md#architecturesystem-context`.
- **No fake data.** If something doesn't work, say so. No mock or synthetic output presented as a result; every result
  in the paper is a measured number or a marked gap.
- **The test rule (hard rule).** One test file a module, holding ONE test function (parametrized cases of one check are
  one), named `test_<invariant>.py`, its docstring naming the break that turns it red; small fixtures. A test file runs
  in at most 60 seconds (`TEST_SECONDS`), the whole suite in at most 10 minutes (`SUITE_SECONDS`), both in the
  Makefile. `make tests` runs the guard (`tools/test_rule/check.py`) first; its lists only shrink. Speed never comes
  from a dropped or loosened check. `docs/bible.md#workflowmodule-standard`.
- **The push gate.** A push to main runs the test rule over the tree and every touched module's test file
  (`.claude/hooks/local/pre-push`); a red refuses the push.
- **Minimal changes.** Don't refactor, rename or "improve" beyond what was asked; scope first (every caller, test and
  config a change reaches). A bug fix fixes the root once.
- **No from-scratch solutions.** Search this codebase, SCORE's body code (`breath/body_layer` copies it), Newton's,
  Blender's and the library's own tools and docs first, then the standard library; ask before building custom.
- **BREATH imports nothing of SCORE.** What SCORE gives a run (its card queue, a paid picture's sender, the vendored
  matte, score_lib's checkout) it gives by environment (`docs/bible.md#architecturesystem-context`); the group test
  `breath/test_breath_reaches_nothing_of_score.py` fails an import or a path into SCORE.
- **Everything a person shows comes from the library** (SCORE's rule): every finish a score_lib surface, never a
  model's baked colour, except a generated model's own texture graded toward the palette (SCORE's written exception).
- **One function, one purpose.** A docstring that needs "and" between two concerns is two functions.
- **No single-letter variable names** in production code (comprehensions and lambdas exempt).
- **Delete dead code.** New non-trivial logic gets a test, in its module's test file.
- **A review finding becomes an issue**, never a comment in the code.
- **Every GitHub issue gets an assignee at creation** (a PRD the owner; a sub-issue its parent's). Address people by
  `@handle`.
- **A new `.md` file needs the owner's go-ahead** (`md_guard.py`); a decision goes on its issue and into its bible
  chapter. A new code directory's `CLAUDE.md` overlay needs no ask.
- **No loose files.** A directory holds subdirectories plus framework files only (`__init__.py`, `__main__.py`, `conftest.py`,
  `pyproject.toml`, `uv.lock`, `Makefile`, `README.md`, `CLAUDE.md`, `CONTEXT.md`, `LICENSE`, `docs/bible.md`).
- **Commits**: imperative, scoped (`module: description`).
- **Quality is never a cost lever.** No lower settings, resolutions or iteration counts for anything that ships;
  savings come from waste only.
- **Judge people side by side.** A change to how a person looks lands only with the photo, the earlier best and the
  new render side by side at the same height, region by region; a number says something changed, only a picture says
  it is right.

## Deployment

Nothing is deployed. A push to `main` publishes the source. SCORE pins a BREATH commit and its images that run a
person's steps install BREATH at that pin; a BREATH change reaches SCORE only when SCORE moves its pin.

**Claude's memory stays private.** `.claude/memory/` is git-ignored. Anything a later session must know goes into the
bible, `CONTEXT.md` or an issue.

## Autonomy boundaries

- Don't continue into adjacent work after the requested task is done.
- Never ship unverified claims (measured numbers, benchmark figures, compatibility).
- Paid runs, machines and model calls wait for the owner's yes; his yes in a session is recorded where SCORE records
  it (SCORE's rules govern spend; BREATH has no money of its own).

## Verification

- On "u sure?" or any audit, recount from scratch.
- For research and citations, check current sources; do not answer from memory.
- Failures propagate. No silent `except: pass` around a write.
