"""Copied from SCORE's `tools/labval/_job.py` at 880e94717 (#254): only what BREATH reaches (floor_under,
written_person, job_of; the peel's MOTOR job), with the sim body stage's constants they read (`score/stages/sim_body`:
REACH from _ground.py, RESIDUAL_FORCE, RESIDUAL_MOMENT, MOVE_MOST and FOLLOWED from _gates.py) and G
(`tools/labval/_files.py`) at the same commit; the stage's RATE and standing_height are `sim_body`'s copy. SCORE keeps
the originals; a fix is made there and copied here.

Its docstring there:

The sim body's run (score/stages/sim_body/inside/sim_body.py) handed LabValidation trials as the stage hands it a
cast: one job.json a trial (its person's rig, segments, targets, mass), the lab's floor a flat square at y = 0
under the clip's path, and a measure folder (tools/cloud/sim_measure: scripts/go.sh, its done markers) that runs every
trial's job once on a rented card."""
import pathlib

import numpy as np

from breath.body_layer import sim_body

G = 9.81  # m/s2: a subject's weight is its mass times this
REACH = 1.0  # metres round a body's clip path (its segments, across the ground) whose solids it may touch
FOLLOWED = 5.0  # degrees
# The residual's limits, the body's weight standing in for the net external force (none is measured here): the force
# at most 2% of it (owner, 2026-10-28, from 5%: AddBiomechanics' published residual forces are "smaller than 2% of peak
# external force", Werling et al. 2023, PLoS ONE 18:e0295152, doi:10.1371/journal.pone.0295152, taken as the
# benchmark only), the moment at most 1% of it times the centre of mass' height (Hicks, Uchida, Seth, Rajagopal and
# Delp 2015, "Is my model good enough?", J Biomech Eng 137(2):020905, section 3.1.3).
RESIDUAL_FORCE = 0.02
RESIDUAL_MOMENT = 0.01
MOVE_MOST = 0.02  # metres: the residual reduction's cap on the pelvis' move off the fitted path


def floor_under(worlds):
    """The lab's floor under a clip (2 x 3 x 3 triangles, y = 0, the person's frame): a square over its segments'
    span across the ground grown by REACH."""
    path = np.asarray(worlds)[:, :, [0, 2], 3].reshape(-1, 2)
    (low_x, low_z), (high_x, high_z) = path.min(axis=0) - REACH, path.max(axis=0) + REACH
    corners = np.array([[low_x, 0.0, low_z], [high_x, 0.0, low_z], [high_x, 0.0, high_z], [low_x, 0.0, high_z]])
    return np.array([corners[[0, 1, 2]], corners[[0, 2, 3]]])


def written_person(name, rig, worlds, segments, kg, folder):
    """One person of a job (inside/sim_body.py's `people` entry) with its targets npz written into `folder`: the
    subject's stated mass (LabValidation's sessionMetadata), its SOMA body's own standing height (the stage's
    `standing_height`: the run's body is the SOMA body's), and each foot's seen stance where the rig has one
    (`_soma.person`'s `stance`), and what the clip rests on beside the floor (its `supports`: a chair, a box) in
    its ground."""
    targets = pathlib.Path(folder) / "targets.npz"
    seen = {"stance": np.asarray(rig["stance"], dtype=bool)} if "stance" in rig else {}
    ground = np.concatenate([floor_under(worlds), np.reshape(rig.get("supports", ()), (-1, 3, 3))])
    np.savez_compressed(targets, world=worlds, ground=ground, points=rig["points"], faces=rig["faces"],
                        weights=rig["weights"], **seen)
    return {"name": name, "kg": float(kg), "height": sim_body.standing_height(rig),
            "rig": {"names": [str(joint) for joint in rig["names"]], "parents": np.asarray(rig["parents"]).tolist(),
                    "bind": np.asarray(rig["bind"]).tolist()}, "segments": list(segments), "targets": str(targets)}


def job_of(people, model):
    """A run's job.json: the stage's rate, Earth's gravity, the fetched model and the stage's own limits and caps; its
    trials followed from their first frame as measured, never eased (inside/eased is for Kimodo's clips)."""
    return {"rate": sim_body.RATE, "clip rate": sim_body.RATE, "gravity": G, "model": str(model), "people": people,
            "eased start": False,
            "residual": {"force": RESIDUAL_FORCE, "moment": RESIDUAL_MOMENT},
            "adjust": {"move most m": MOVE_MOST, "turn most deg": FOLLOWED,
                       "follows deg": FOLLOWED}}
