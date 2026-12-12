"""Copied from SCORE's `tools/labval/_soma.py` at 880e94717 (#254): only what BREATH reaches (UNSEEN, roots_fixed,
kept, merged; the peel's SOMA body on the walk's joints). SCORE keeps the original; a fix is made there and copied
here.

Its docstring there:

A GEM-X SOMA body (on_gemx.py's npz: SOMA's 78 public joints, its world transforms every frame, the person's own
bind, rest mesh, faces and skin weights) as the sim body stage hands a person to its run: the rig's 27 joints (the
fingers, jaw and eyes merged into what is left above them, as the people route drops them: body.py's UNSEEN), each
joint's frame turned onto the clips rig's template frame (a relabelling of the joint's axes, its bind turned with it,
so the skin and the movement are the same to the last bit of rounding: the static calibration table is read on the
template's frames), and the clip put on the floor: first as a whole, its feet's lowest point over the clip at y = 0
(GEM-X's raw world has no floor of its own; its Contact/IK postprocess, left off, is what would ground it), then as
the stage stands every clip (`sim_body.stood`). Both move only the travelling joint up or down.
SOMA's shape and pose are never changed (#70: SOMA is the truth)."""
import numpy as np

# The joints the people route drops (tools/characters/people/body.py UNSEEN).
UNSEEN = ("Thumb", "Index", "Middle", "Ring", "Pinky", "Jaw", "Eye")


def roots_fixed(parents):
    """SOMA's parents with its root (its own parent, or none) as -1."""
    return np.array([-1 if parent < 0 or parent == joint else parent for joint, parent in enumerate(parents)])


def kept(names, parents):
    """(the kept joints' old numbers, their parents in the new numbering, each old joint's carrier in the new)."""
    keep = [not any(mark in name for mark in UNSEEN) for name in names]
    number = {old: new for new, old in enumerate(joint for joint, yes in enumerate(keep) if yes)}
    carriers = []
    for joint in range(len(names)):
        walk = joint
        while not keep[walk]:
            if parents[walk] < 0:
                raise ValueError(f"{names[joint]} hangs from no kept joint")
            walk = parents[walk]
        carriers.append(number[walk])
    joints = sorted(number)
    return joints, np.array([-1 if parents[joint] < 0 else number[parents[joint]] for joint in joints]), carriers


def merged(weights, carriers, count):
    """Each dropped joint's skin weight handed to its carrier."""
    found = np.zeros((len(weights), count))
    for joint, carrier in enumerate(carriers):
        found[:, carrier] += weights[:, joint]
    return found
