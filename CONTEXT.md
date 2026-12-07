# BREATH — Domain Context

Canonical vocabulary for this codebase: the terms that mean something specific here, each with the aliases to avoid
(`_Avoid_:`). [`grill`](.claude/skills/grill/) challenges new terms against it and writes new ones here inline.
Glossary only; how things work lives in [`docs/bible.md`](docs/bible.md). Format:
[`.claude/skills/grill/CONTEXT-FORMAT.md`](.claude/skills/grill/CONTEXT-FORMAT.md).

## Language

- **soul** — the checked-in voice spec [`.claude/soul.md`](.claude/soul.md), shared with SCORE. _Avoid_: style guide.
- **bible** — [`docs/bible.md`](docs/bible.md), one file, chaptered: the single source of truth for how BREATH works.
  _Avoid_: docs, wiki, handbook.
- **shared harness** — the skills, hooks, settings, soul and code index this repository copies from SCORE and locks in
  `.claude/harness.lock`. _Avoid_: template, boilerplate.
- **BREATH** — Building Realistic, Editable, Anatomical Twins of Humans: the people pipeline as its own public MIT
  repository, pinned by SCORE the way it pins MOTOR. From one photo it makes the generated person whole, every layer.
  _Avoid_: people repo, avatar maker, digital human, MetaHuman.
- **SCORE** — the environment framework that pins BREATH and runs it: its card queue, its cluster pods and its spend
  are SCORE's; BREATH has no money of its own. _Avoid_: the host, the parent repo.

## The person

- **generated person** — one whole clothed person made by TRELLIS.2 from one photo of them, then split into its parts
  and each part refined: its clothes and shoes kept as generated; its head made again from a separate close-up of the
  same head; its hair split off that head and regrown as strands in the generated shape; the face refined to high
  detail. _Avoid_: AI person, scan, avatar, still (a still is the unsplit model).
- **still** — the unsplit TRELLIS.2 model of a person or a suit, before it is rigged (`still_rig`). _Avoid_: scan.
- **person record** — one person's file (`breath/data/records/<name>.json`): her measures, her sources and her
  garments' own values; code reads them there and never types one again. _Avoid_: config, profile.
- **SOMA** — the body model under the skin: its mean surface fitted to the person's own build, its segments the rig's.
  _Avoid_: the skin model, the mannequin.
- **own body** — the person's SOMA body read from her photo (SAM 3D Body's read inverted onto SOMA), so every bone is
  hers. _Avoid_: default body, mean body.
- **mannequin** — the grey ghost of the person's own body, arms out, that each garment's picture is drawn on before it
  is made a model. _Avoid_: dummy, dress form.
- **library body** — the body a garment model was first placed and fitted on, before it is carried onto her own.
  _Avoid_: base body.
- **sheet** — one garment's clean simulation surface, under to over, that Newton drapes; its model is then carried on
  the moving sheet (`sheet_bound`). _Avoid_: cloth mesh, proxy.
- **twin** — the render of a person in the photo's own studio light and framing, judged side by side with the photo.
  _Avoid_: comparison render.
- **the peel** — the README's demo: one person outside, dressed and walking, then her skin, then her SOMA body, then
  MOTOR's bones and muscles, each wiped over the one before. _Avoid_: x-ray, cutaway.
- **sim body** — MOTOR's musculoskeletal twin of the person, under her SOMA body; MOTOR's, not made here.
  _Avoid_: skeleton, ragdoll.

## The code

- **body layer** — the pieces of SCORE's body code BREATH stands on (how a clip plays on a build, the rig's measures,
  the skin a joint set carries, the glTF readers and writer), copied into `breath/body_layer` with only what BREATH
  reaches; SCORE keeps the originals. _Avoid_: utils, shared code.
- **card queue** — the caller's queue that lets one card job run at a time (`BREATH_CARD_QUEUE`; SCORE's); without
  one a card step runs as it is. _Avoid_: GPU lock.
