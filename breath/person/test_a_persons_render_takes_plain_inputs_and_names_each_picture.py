"""A person's Blender steps take plain inputs, and her render input names every picture the render writes (#223).

One row a case: what is measured (a Blender module's reads at import, the render input's pictures for her record) and
what it must be. Her route's gates, steps and pods are SCORE's runner's (`tools/characters/person/route.py`) and are
tested there.

Breaks (each applied once, seen red, reverted), in render_input.py and the Blender modules:
- `ARGS = sys.argv[sys.argv.index("--") + 1:]` put back at blender_body.py's top: the argv row turns red;
- `blender_body.one_skin = ...` (render_27's patch) added to blender_render.py: the argv row turns red;
- render_input.expected's non-denim masks dropped: the front row turns red.
"""
import ast
import pathlib

import pytest

from breath.person import record, render_input

HERE = pathlib.Path(__file__).resolve().parent
BLENDER_MODULES = sorted((HERE.parent / "generated").glob("blender_*.py")) + [HERE / "blender_render.py"]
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


A = record.read("a_stairwell_woman")
A_FRONT = {"out": "/r", "shots": ["front"],
           "garments": [{"name": item["name"], "drawn": item["drawn"]} for item in A["garments"]]}
MEASURES = {
    "argv": lambda path: [] if path.name in GENERATION_ONE else read_at_import(path),
    "pictures": lambda given: [path.name for path in render_input.expected(given, 96)],
}
ROWS = [*((f"argv {path.name}", "argv", path, []) for path in BLENDER_MODULES),
        ("a's front and its masks", "pictures", A_FRONT,
         ["front.png", "front_tee_mask.png", "front_puffer_mask.png"])]


@pytest.mark.parametrize("measure,given,expected", [row[1:] for row in ROWS], ids=[row[0] for row in ROWS])
def test_a_persons_render_takes_plain_inputs_and_names_each_picture(measure, given, expected):
    assert MEASURES[measure](given) == expected
