# breath/person/

A generated person's record and render (#223; a28's render_27.py and body_frames.py brought in). Experimental, like
`../generated/`.

- **The record is the person.** Her measures, her sources and her garments' own values (cuts, collar depth, hood, the
  jeans' construction and thread, the puffer's front, its Newton bending, the hair's clearances, the render's samples)
  are one file, `breath/data/records/<name>.json` (`record.py` documents it). Code reads them there; a value typed
  again in a module is a fault. `generated.person.PEOPLE` is the table of records; `sheet_bound`'s jeans and puffer
  constants are read off a's record until its steps take the garment from the route.
- **The route is SCORE's.** `tools/characters/person/route.py` in SCORE runs her steps in order (its card queue and
  cluster pods, the gates a28 set: sheets, walk, drawn garments inside nothing), each step a `python -m breath...`
  module or a Blender script of this package. BREATH holds what the steps compute; SCORE holds where and when they
  run and what they cost.
- **The renderer takes one plain file.** `render_input.py` is what `blender_render.py` is handed (`blender -b --python
  blender_render.py -- <render_input.json>`). No Blender module here or in `../generated/` reads `sys.argv` at import or
  patches another module; its arguments are read in its `main()`. The test fails a module that does.
- **Garments are carried, then cut.** Each garment model was placed and fitted on a library body (the record's
  `library_body`, placed by its `placed_by`); the `carry_<name>` steps carry it onto her own shod body by the two
  bodies' surfaces (`../generated/surface_carry.py`, garm70), and every step after reads the carried model, placed by
  the record's `identity` (`route.CARRIED`). The test fails a step after the carry that reads a garment as placed on the
  library body. Every step from the carry on reads a model in the pictured pose (each upper arm at
  `mannequin.POSE_DEG`); a model whose sleeves hang otherwise (c's roll-neck, the worn fit's model) says
  `sleeves_laid` in its record, and the carry lays its sleeves on those arms first (`surface_carry.sleeves_laid`).
  The carry mends the model before it moves it (`surface_carry.mended`): a slit that lets the eye through to the skin
  is closed and a wall pushed out through the one over it laid back (a piece wound inside out is left as it is). A
  model's fault the library body's pose hid is turned toward the eye by her own body (a's jeans' inner-hem slit, 13
  degrees, #223 hems): judge a carried garment from several turns, never the front alone.
- **With `--cluster` nothing that computes runs on this PC** (owner, garm74: "why u using my card"): every such step is a
  `people_cloud.py` spec, waiting for its pod however long; only the Newton job's settings, the fabrics' and tops'
  copies and the gates' reads run here. A pod is sent everything it reads: its module's imports and module-level paths
  (`route.CODE`: tools/props, data/people and data/library were garm74 to 76's misses), every path its arguments name,
  and derived folders such as a head's `../hair` (body.py's `groom_of`). The test follows each pod step's imports and
  fails one that misses a folder. Without `--cluster`, card work goes through the card queue, one Blender at a time
  (`../CLAUDE.md`).
- **The twin.** `--twin <capture key>` draws the stills in the photo twin's studio (`../whole/render.py`'s `studio`,
  `twin_framed`, `twin_exposed`), into `renders_twin/`; without it the park, into `renders/`.
- **The peel** (#254): `peel.py` makes the inner layers' inputs off her walk and her own SOMA body (her SOMA
  body on the walk's joints, MOTOR's job with the walk carried forward off its treadmill), `peel_motor.py` runs MOTOR
  and its prepare step on a newton pod, `blender_peel.py` draws her skin, SOMA body and MOTOR's MyoFullBody in the
  dressed film's own park, camera and frames. Their docstrings have the commands.
- Test: `test_a_persons_render_takes_plain_inputs_and_names_each_picture.py`.
