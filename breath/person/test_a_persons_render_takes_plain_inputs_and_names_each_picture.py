"""A person's Blender steps take plain inputs, and her render input names every picture the render writes (#223).

One row a case: what is measured (a Blender module's reads at import, the render input's pictures, paths and marks
for her record, the peel's carry off its treadmill, her strand finishes' swatch table) and what it must be. Her route's gates, steps and pods are SCORE's runner's (`tools/characters/person/route.py`) and are
tested there.

Breaks (each applied once, seen red, reverted), in render_input.py, peel.py, ../generated/fibre.py and the Blender
modules:
- `ARGS = sys.argv[sys.argv.index("--") + 1:]` put back at blender_body.py's top: the argv row turns red;
- `blender_body.one_skin = ...` (render_27's patch) added to blender_render.py: the argv row turns red;
- render_input.expected's non-denim masks dropped: the front row turns red;
- peel.travel following the higher foot (`argmax`): the treadmill row turns red;
- render_input.paths_of asking the denim's fabrics and tones of every render (b and c wear none): the no-denim row
  turns red;
- fibre.stale_fits comparing nothing (a's hair fitted on the Standard swatch table drawn redder and darker in PBR
  Neutral, 2026-12-11): the stale fit row turns red;
- render_input.drawn_marks drawing a bind's marks whatever the garment is drawn as (c's plain trousers carry the jeans'
  marks; her render read a denim folder she has none of and every pod failed, 2026-12-12): the plain trousers' marks
  row turns red.
SCORE's route test keeps these rows too, through its route (`route.stale_fibres`); these drive BREATH's own functions.
"""
import ast
import json
import pathlib
import tempfile

import numpy as np
import pytest

from breath.generated import fibre
from breath.person import peel, record, render_input

HERE = pathlib.Path(__file__).resolve().parent
BLENDER_MODULES = sorted((HERE.parent / "generated").glob("blender_*.py")) + [HERE / "blender_render.py",
                                                                              HERE / "blender_peel.py"]
FEET_NAMES = [joint for foot in peel.FEET for joint in foot]
GENERATION_ONE = {"blender_person.py"}  # gen-1's person draw, its arguments still read at import (not a28's route)


def read_at_import(path):
    """A Blender module's top-level statements that read sys.argv or set another module's attribute (a patch)."""
    found = []
    for statement in ast.parse(path.read_text()).body:
        if isinstance(statement, (ast.FunctionDef, ast.ClassDef)):
            continue
        for node in ast.walk(statement):
            if isinstance(node, ast.Attribute) and node.attr == "argv":
                found.append(f"{path.name}:{node.lineno} reads sys.argv")
            if (isinstance(node, ast.Assign) and any(isinstance(target, ast.Attribute)
                                                     and isinstance(target.value, ast.Name) for target in node.targets)):
                found.append(f"{path.name}:{node.lineno} sets another module's attribute")
    return found


def treadmill():
    """Three frames of a walk in place: the left foot on the floor sliding 0.1 m back a frame, the right swinging
    forward 0.1 m over it."""
    worlds = np.tile(np.eye(4), (3, len(FEET_NAMES), 1, 1))
    for frame in range(3):
        for joint, name in enumerate(FEET_NAMES):
            left = name.startswith("Left")
            worlds[frame, joint, :3, 3] = (0.1 if left else -0.1, 0.0 if left else 0.2, (-0.1 if left else 0.1) * frame)
    return worlds


def marks_drawn(drawn):
    """render_input.drawn_marks of a bind carrying a fly and a whiskers mark, the denim folder holding the fly's
    surface, for a garment drawn as `drawn` (the denim folder None unless denim)."""
    with tempfile.TemporaryDirectory() as folder:
        (pathlib.Path(folder) / "fly_jeans_gold").mkdir()
        keys = ["rest", "faces", "mark/fly_jeans_gold", "mark/whiskers_denim_fade"]
        return render_input.drawn_marks(keys, drawn, folder if drawn == "denim" else None)


def fits_stale(stamped):
    """fibre.stale_fits of a render's hair and lids folders each holding a fibre.json, the hair's finish fitted on the
    repo's swatch table when `stamped`, else on an older one (no stamp), the lids' on the repo's: the faults'
    finishes."""
    with tempfile.TemporaryDirectory() as folder:
        hair, lids = pathlib.Path(folder) / "hair", pathlib.Path(folder) / "head" / "lids"
        lids.mkdir(parents=True)
        hair.mkdir()
        current = {"melanin": 0.66, "redness": 0.0, "table": fibre.table_stamp()}
        (hair / "fibre.json").write_text(json.dumps({"hair": current if stamped else {"melanin": 0.85,
                                                                                        "redness": 1.0}}))
        (lids / "fibre.json").write_text(json.dumps({"lashes": current, "brows": current}))
        return [fault.split(" fitted")[0].split("/")[-1] for fault in fibre.stale_fits([hair, lids])]


A = record.read("a_stairwell_woman")
A_FRONT = {"out": "/r", "shots": ["front"],
           "garments": [{"name": item["name"], "drawn": item["drawn"]} for item in A["garments"]]}
MEASURES = {
    "argv": lambda path: [] if path.name in GENERATION_ONE else read_at_import(path),
    "pictures": lambda given: [path.name for path in render_input.expected(given, 96)],
    "carry": lambda worlds: np.round(peel.travel(worlds, FEET_NAMES), 6).tolist(),
    "denim asked": lambda drawn: set(render_input.DENIM) <= set(render_input.paths_of(
        {"garments": [{"name": kind, "drawn": kind} for kind in drawn]})),
    "stale fit": fits_stale,
    "marks": marks_drawn,
}
ROWS = [*((f"argv {path.name}", "argv", path, []) for path in BLENDER_MODULES),
        ("a's front and its masks", "pictures", A_FRONT,
         ["front.png", "front_tee_mask.png", "front_puffer_mask.png"]),
        ("a render with no denim asks no denim fabrics or tones", "denim asked", ["fleece", "melton"], False),
        ("a render with denim asks its fabrics and tones", "denim asked", ["jersey", "denim"], True),
        ("a hair finish fitted on an older swatch table is stale", "stale fit", False, ["fibre.json hair"]),
        ("finishes fitted on the repo's swatch table pass", "stale fit", True, []),
        ("a denim garment draws the marks its fabrics hold", "marks", "denim", ["fly_jeans_gold"]),
        ("plain trousers draw none of the jeans' marks their bind carries", "marks", "wool", []),
        ("a walk in place is carried forward by its stance foot's slide", "carry", treadmill(),
         [[0.0, 0.0, 0.0], [0.0, 0.0, 0.1], [0.0, 0.0, 0.2]])]


@pytest.mark.parametrize("measure,given,expected", [row[1:] for row in ROWS], ids=[row[0] for row in ROWS])
def test_a_persons_render_takes_plain_inputs_and_names_each_picture(measure, given, expected):
    assert MEASURES[measure](given) == expected
