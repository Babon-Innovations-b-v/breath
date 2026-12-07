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
- **The twin.** A render input with a twin capture key (the route's `--twin`) draws the stills in the photo twin's studio (`../whole/render.py`'s `studio`,
  `twin_framed`, `twin_exposed`), into `renders_twin/`; without it the park, into `renders/`.
- **The peel** (#254): `peel.py` makes the inner layers' inputs off her walk and her own SOMA body (her SOMA
  body on the walk's joints, MOTOR's job with the walk carried forward off its treadmill), `peel_motor.py` runs MOTOR
  and its prepare step on a newton pod, `blender_peel.py` draws her skin, SOMA body and MOTOR's MyoFullBody in the
  dressed film's own park, camera and frames. Their docstrings have the commands.
- Test: `test_a_persons_render_takes_plain_inputs_and_names_each_picture.py`.
