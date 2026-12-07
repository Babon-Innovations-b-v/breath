# breath/body_layer/

The pieces of SCORE's body layer BREATH stands on, copied on the move (#254): only what BREATH's modules reach, each
file headed with the SCORE file and commit it came from.

- **SCORE keeps the originals.** A fix is made in SCORE first and copied here, as the test rule's guard is; a copy
  never grows past what BREATH reaches. The end state is the other way round (SCORE importing these from BREATH);
  until then the two are held equal by hand.
- **Plain imports.** `still_rig.py` runs as a script with this folder on `sys.path` (`import glb`, `import prop_rig`,
  `import skel_usd`), so a copy that those three read imports nothing of the package.
- Test: `test_a_clip_played_on_a_build_stands_its_feet_where_its_bind_does.py` (SCORE's played rows on the copy).
