# The bible

The single source of truth for how BREATH works. One file, chaptered. A chapter ID is the slug after the `##` (for
example `architecture/system-context`); root [`CLAUDE.md`](../CLAUDE.md)'s chapter map points at it, and a link reads
`docs/bible.md#architecturesystem-context`.

Read the chapter the work touches, never the whole file. When you learn something load-bearing that a future reader
would otherwise re-derive from code, write it into its chapter in the same session. When a chapter contradicts the
code, the code wins and the chapter is fixed on the spot. Vocabulary is in [`CONTEXT.md`](../CONTEXT.md), the state of
ongoing work on its GitHub issue, history in git. Each directory's own rules are in its overlay.

---

## architecture/system-context

BREATH makes one person from one photo, every layer of her, as plain files: the generated person (TRELLIS.2 from the
photo, split and refined), her own SOMA body read from the photo, her head and strand hair, her skin, her clothes
sewn or carried onto her and draped by Newton, her shoes, rigged to walk. SCORE pins BREATH and runs it: it decides
where each step runs (this PC's card through its card queue, or its cluster pods) and what it costs. MOTOR, pinned the
same way, puts the bones and muscles under her.

- `breath/generated` — the generated person's steps (body, head, eyes, hair regrown, garments carried, sheets, the
  walk, the drawn garments); `breath/person` her record and render; `breath/still_rig` a still rigged on a body's
  skeleton; `breath/posture` a relaxed clip stood at ease; `breath/whole`, `breath/face`, `breath/hair` the built-up
  person, face and strand hair; `breath/garments` and `breath/accessories` sewn clothes, shoes and belt;
  `breath/body_layer` the pieces of SCORE's body code these stand on; `breath/data` the records, outfits, fabrics,
  hair and head marks, and the cloth table.
- **BREATH imports nothing of SCORE** and names no path into SCORE's checkout (`breath/test_breath_reaches_nothing_of_score.py`).
  What SCORE gives a run it gives by environment: `BREATH_CARD_QUEUE` (its card queue), `BREATH_PICTURE_SENDER` (a paid
  picture: its spend ticket and its key), `IMAGE_TO_3DLAB` (its vendored matte), `SCORE_LIB_ROOT` (score_lib's
  checkout), `PROPS_HOME` (the home its caches and Python environments sit in).

## build/release

- **Python 3.11 or 3.12**, SCORE's; the pins in `pyproject.toml` are the versions SCORE's `uv.lock` held on the move.
  `uv.lock` is committed; `make env` builds `.venv` from it. A pin changes here and in SCORE together.
- **The package** is `breath/` (built by `uv_build`, its records inside it), installable by commit:
  `breath @ git+https://github.com/Babon-Innovations-b-v/breath@<sha>`. SCORE pins a commit.
- **Tests**: `make tests` runs the test rule's guard over every module, then every test file side by side, each in a
  sandbox home (`.claude/scripts/sandbox-home.py`, `conftest.py`) and killed at `TEST_SECONDS` (60). The push gate
  (`.claude/hooks/local/pre-push`) runs the guard and every touched module's test file on a push to main.
- **Releases**: none yet. A push to main publishes the source.

**The move from SCORE (SCORE #254, 2026-12-07).**

1. `tools/characters/{generated,hair,garments,accessories,face,still_rig,whole,posture,person}` and
   `data/people/{fabrics,hair,head,outfits,records}` came in with their history (a subdirectory filter of SCORE's
   history), rewritten to `breath/<name>` and `breath/data/<name>`.
2. What stayed SCORE's: the person's route (`tools/characters/person/route.py`: its card queue, cluster pods and their
   gates), the place clips for player models (`still_rig`'s `clips_added.py` and `place_clips.py`, now SCORE's
   `tools/characters/clips`), the cast rows and body specs (`data/people/rows.json`, `data/people/specs`).
3. SCORE's body code the moved modules reach (its played clips, the sim body's `person_rig`, people_cloth's skinning,
   the maker's `prop_rig` and `pokes`, people's `glb` and `stance`, `skel_usd`, props' `glb_file`, the landmark table,
   place_build's grade, physics' `newton_env.sh`, `data/physics/cloth.json`) was copied into `breath/body_layer`,
   `breath/garments/inside` and `breath/data`, only what is reached. Moving that layer itself here, with SCORE
   importing it, reaches about forty SCORE import sites, several inside Blender or on rented machines: a later step.
4. The guard's lists took the moved files' entries as SCORE held them that day (`breath/garments/inside` untested),
   and the shared harness's folders SCORE's entries for them.
5. **Carried again on 2026-12-12** (SCORE `6e292caf7..880e94717`, 48 commits on the moved paths): `git format-patch`
   of those paths, their headers rewritten to `breath/`, applied with `git am -3`, each commit naming its SCORE commit;
   a conflict took SCORE's side with its names rewritten, then BREATH's own changes were checked kept file by file.
   The next carry starts at `880e94717`. The route's changes stayed in SCORE; the peel (`breath/person/peel.py`) reached
   SCORE's lab validation and sim body, now `body_layer/soma_joints.py`, `body_layer/motor_job.py` and `sim_body`'s
   `segments_of` and `standing_height`.

## workflow/loop

SCORE's loop, through the shared skills: grill → to-prd → code → close. A conversation is a task; its plan is a PRD
issue on this repository, a grabbable piece a sub-issue under it. Commits are imperative and scoped
(`module: description`) and go straight to main. One agent per area at a time; an agent runs its own module's test
locally, pushes and stops.

## workflow/module-standard

SCORE's house standard, kept the same here so a reader of either can predict the other:

- **One interface, one directory.** A module is a directory with an obvious way in (`__init__.py`); files outside the
  interface are private (`_prefix`).
- **Deep over shallow**; **one function, one purpose**; **every directory carries its overlay** once it has rules.
- **Tests sit with the module**, one file a module (a `tests/` folder counting as its parent's), named for the invariant
  (`test_<invariant>.py`), ONE test function, driving the public interface. A test gives an input whose answer is known
  apart from the code (by hand, from the data, from a published value) or checks a property that must hold. No shape
  tests, no echo tests. Every test can fail: its docstring names each break, applied once, seen red and reverted.
- **Budgets**: a test file at most 60 seconds, the whole suite at most 10 minutes (owner, 2026-11-07). Speed never
  comes from a dropped or loosened check.
- **The guard** (`tools/test_rule/check.py`, SCORE's, copied) enforces all of it; its lists only shrink.
- **Failures propagate.** A failure the caller can act on raises a typed error; one nothing can act on crashes loudly.
