"""The copied body layer: a clip played on a build (a toy chain Root, Hips, LeftLeg, LeftFoot, RightFoot) keeps its
rotations and its travel, takes the build's bones whatever offsets the clip itself carries, and every clip is lifted so
the standing clip's first frame puts the feet where the build's bind does (SCORE's played rows, on BREATH's copy); and
a point the skin carries rides its joints' moves off the bind, its weights shared (`people_cloth.skinned`).

Breaks (each applied once, seen red, reverted):
- laid's `moved[:, joint, :3, 3] = offsets[joint]` dropped: the clip's own 5 cm short leg is played, the foot 5 cm high.
- floor_lift's `bind[feet, 1, 3].min() - world[...]` made `0.0`: the standing foot stands where the short clip put it.
- clip_local's `*= scale` dropped: a build 1.1 times the rig travels as far as the rig.
- chained's `world[:, parents[joint]] @ local[:, joint]` made `local[:, joint] @ world[:, parents[joint]]`: a turned
  hip carries its leg the wrong way.
- skinned's division by the weights' sum dropped: the evenly weighed point is carried twice, to 2 m along x.
"""
import numpy as np
import pytest

from breath.body_layer import people_cloth, played

NAMES = ["Root", "Hips", "LeftLeg", "LeftFoot", "RightFoot"]
PARENTS = np.array([-1, 0, 1, 2, 1])
BIND_OFFSETS = np.array([[0.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.1, 0.0, 0.0], [0.0, -0.9, 0.0], [-0.1, -0.9, 0.0]])


def placed(offsets, turn_hips=0.0, frames=2, hips=1.0):
    """Frames x joints x 4 x 4 transforms against the parents at `offsets`, the Hips `hips` high, turned `turn_hips`
    about z and walking 0.1 m a frame along x."""
    local = np.tile(np.eye(4), (frames, len(NAMES), 1, 1))
    local[:, :, :3, 3] = offsets
    local[:, 1, 1, 3] = hips
    local[:, 1, 0, 3] = 0.1 * np.arange(frames)
    cos, sin = np.cos(turn_hips), np.sin(turn_hips)
    local[:, 1, :2, :2] = [[cos, -sin], [sin, cos]]
    return local


def toy():
    """The rig: its bind at BIND_OFFSETS; its clips posed on a body whose legs are 5 cm short (people-clips-made's
    are, #70), the Hips 3 cm under the bind's, the standing clip upright, the walking one turned 90 degrees at the
    hips."""
    short = BIND_OFFSETS.copy()
    short[3:, 1] += 0.05
    bind = played.chained(placed(BIND_OFFSETS, frames=1), PARENTS)[0]
    return {"bind": bind, "clip_standing": placed(short, hips=0.97), "clip_walking": placed(short, np.pi / 2, hips=0.97)}


def played_at(clip, scale, lift, frame):
    """Where each joint stands on `frame` of `clip` played on the toy build at `scale`, lifted by `lift` ("floor": the
    floor lift)."""
    rig = toy()
    bones = {"offsets": BIND_OFFSETS, "parents": PARENTS, "bind": rig["bind"]}
    lift = played.floor_lift(rig, bones, NAMES, scale) if lift == "floor" else lift
    return played.chained(played.clip_local(rig, clip, BIND_OFFSETS, PARENTS, scale, lift), PARENTS)[frame, :, :3, 3]


def carried():
    """A point 1 m along x, weighed equally (1 and 1, unnormalised) on a joint that stays and one moved 0.2 m up: where
    the skin carries it."""
    bind = np.tile(np.eye(4), (2, 1, 1))
    worlds = np.tile(np.eye(4), (1, 2, 1, 1))
    worlds[0, 1, 1, 3] = 0.2
    return people_cloth.skinned(np.array([[1.0, 0.0, 0.0]]), np.array([[0, 1]]), np.array([[1.0, 1.0]]), worlds,
                                bind)[0, 0]


BIND_FEET = played.chained(placed(BIND_OFFSETS, frames=1), PARENTS)[0, 3:, :3, 3]
# What each case reads and where it must stand: the standing feet on the bind's; a turned hip carrying its leg on the
# build's bones; a build 1.1 times the rig travelling 1.1 times as far (a 0.97 m Hips at 1.067 m); the half-and-half
# point lifted half the way.
ROWS = [
    ("the standing feet where the bind puts them", lambda: played_at("standing", 1.0, "floor", 0)[3:], BIND_FEET),
    ("a turned hip carries its leg on the build bones", lambda: played_at("walking", 1.0, 0.0, 1)[2:4],
     [[0.1, 1.07, 0.0], [1.0, 1.07, 0.0]]),
    ("a bigger build travels further", lambda: played_at("walking", 1.1, 0.02, 1)[1:4],
     [[0.11, 1.087, 0.0], [0.11, 1.187, 0.0], [1.01, 1.187, 0.0]]),
    ("the skin carries a shared point half the way", carried, [1.0, 0.1, 0.0]),
]


@pytest.mark.parametrize("measured,expected", [row[1:] for row in ROWS], ids=[row[0] for row in ROWS])
def test_a_clip_played_on_a_build_stands_its_feet_where_its_bind_does(measured, expected):
    assert measured() == pytest.approx(np.asarray(expected))
