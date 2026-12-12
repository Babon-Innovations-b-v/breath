"""BREATH stands alone: no module of it imports SCORE's code or names a path into SCORE's checkout, so SCORE can pin
BREATH without BREATH needing SCORE back (#254). One row a module folder.

Breaks (each applied once, seen red, reverted):
- `from score.stages.people_cloth import skinned` put back in garments/__init__.py: the garments row turns red;
- `sys.path.insert(0, str(HERE.parent / "maker"))` put back in still_rig.py: the still_rig row turns red;
- `REPO / "tools/cloud/backends/card_queue.py"` put back in garments/__init__.py: the garments row turns red.
"""
import ast
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent
SCORE_PACKAGES = ("score", "tools")
# SCORE's folders a moved module once put on sys.path or named from the repository root. A folder's bare name
# ('"people"') is a fault wherever it stands but as a mapping's key: MOTOR's job names its persons "people"
# (body_layer/motor_job.py), and a key is never put on sys.path.
SCORE_FOLDERS = ("score/", "tools/", "vendor/", "data/physics", "data/people", '"maker"', '"people"', '"cloud"')


def faults(path):
    """Each import of a SCORE package and each string that is a path from SCORE's root or one of its folders put on
    sys.path, outside docstrings (and a bare folder name outside a mapping's keys), in one file."""
    tree = ast.parse(path.read_text())
    keys = {id(key) for node in ast.walk(tree) if isinstance(node, ast.Dict) for key in node.keys if key is not None}
    docstrings = {id(node.body[0].value) for node in ast.walk(tree)
                  if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                  and node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)}
    found = []
    for node in ast.walk(tree):
        names = ([alias.name for alias in node.names] if isinstance(node, ast.Import) else
                 [node.module] if isinstance(node, ast.ImportFrom) and node.module and not node.level else [])
        found += [f"{path.name}:{node.lineno} imports {name}" for name in names
                  if name.split(".")[0] in SCORE_PACKAGES]
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
            found += [f"{path.name}:{node.lineno} names {folder}" for folder in SCORE_FOLDERS
                      if (node.value == folder.strip('"') and not (folder.startswith('"') and id(node) in keys))
                      or (not folder.startswith('"') and node.value.startswith(folder))]
    return found


FOLDERS = sorted({path.parent for path in HERE.rglob("*.py")} - {HERE})


@pytest.mark.parametrize("folder", FOLDERS, ids=[str(folder.relative_to(HERE)) for folder in FOLDERS])
def test_breath_reaches_nothing_of_score(folder):
    assert [fault for path in sorted(folder.glob("*.py")) for fault in faults(path)] == []
