"""Copied from SCORE's `score/stages/sim_body/_body.py` at 6e292caf7 (#254): only what BREATH reaches (person_rig),
without its Kimodo foot-contact branch (BREATH plays no clip with contacts); NOT_SEGMENTS, segments_of and
standing_height (the peel's MOTOR job) at 880e94717. SCORE keeps the original; a fix is made
there and copied here.

Its docstring there:

The sim body stage's body: a person's rig at its own build (`person_rig`, its clips played as the people build
plays them: `tools.characters.played`), its segments, its clips' frames and its mass by #64's rule.
"""
import numpy as np
from breath.body_layer import played


RATE = 30.0  # the rig's clips (tools/characters/skel_usd.py RATE)
# SOMA joints that carry no segment: the ground point under the body and the end sites.
NOT_SEGMENTS = ("Root", "HeadEnd", "LeftToeEnd", "RightToeEnd")
# A clip's standing feet stood on the bind's floor (`stood`, #70, 2026-11-05: the mean body's pickup, Kimodo's own,
# floated its skin 5 to 7 mm over its floor on frames 15 to 30, past the contact's 5 mm, so the ground pushed nothing
# and its 630 N of weight sat on the pelvis' residual). Each foot's joints (with its toes and their end), a foot
# standing when its sole moves slower than STANCE_SPEED along the floor under STANCE_HIGH over it.
FEET = (("LeftFoot", "LeftToeBase", "LeftToeEnd"), ("RightFoot", "RightToeBase", "RightToeEnd"))
STANCE_SPEED = 0.2  # m/s
STANCE_HIGH = 0.03  # m
SOLE = 0.01  # m: a foot's sole is its skin within this of its lowest point
TOE_FLOOR = 1e-4  # m: a foot's skin this little under its floor is on it
STOOD_HZ = 3.0  # the stood move's smoothness, half the path's 6 Hz low pass (inside/fit, Winter 2009)
# Each leg's thigh, shin and foot, the knee bent so a lowered seated body keeps its feet where they were (`bent_down`).
LEGS = (("LeftLeg", "LeftShin", "LeftFoot"), ("RightLeg", "RightShin", "RightFoot"))


def bind_offsets(rig):
    """Each joint's offset against its parent at the rig's own bind (the root's: its bind's place)."""
    bind = np.asarray(rig["bind"], dtype=float)
    return np.array([bind[joint] if parent < 0 else np.linalg.inv(bind[parent]) @ bind[joint]
                     for joint, parent in enumerate(rig["parents"])])[:, :3, 3]


def played_build(rig, built):
    """(the build, its size over the rig's, the floor lift) a person's clips are played at (person_rig's): the built
    body's (with none, the rig's own bind), its Hips' height over the rig's, the lift that stands the standing
    clip's first frame's feet where the build's bind does."""
    if built is None:
        built = {"bind": rig["bind"], "offsets": bind_offsets(rig), "source_points": rig["points"]}
    names = [str(name) for name in rig["names"]]
    hips = played.TRAVELLING_JOINT
    if names[hips] != "Hips":
        raise ValueError(f"the rig's travelling joint is {names[hips]}, not Hips")
    size = float(built["bind"][hips, 1, 3] / rig["bind"][hips, 1, 3])
    bones = {"offsets": built["offsets"], "parents": rig["parents"], "bind": built["bind"]}
    return built, size, played.floor_lift(rig, bones, names, size)


def soles(rig, local):
    """Each foot's sole over the bind's floor on every frame of `local` (the clip against its parents) on `rig`'s bind,
    surface and weights: (its lowest skin point's height, m; its sole's speed along the floor, m/s, the slower of the
    steps into and out of the frame), each frames x feet, and the lowest of the skin no foot carries (m, frames); a
    foot is the skin its FEET joints carry most."""
    names = [str(name) for name in rig["names"]]
    skinning = played.chained(np.asarray(local, dtype=float), rig["parents"]) @ np.linalg.inv(np.asarray(rig["bind"]))
    weights, points = np.asarray(rig["weights"], dtype=float), np.asarray(rig["points"], dtype=float)
    heights, speeds, feet = [], [], np.zeros(len(points), dtype=bool)
    for foot in FEET:
        mine = np.flatnonzero(np.isin(weights.argmax(axis=1), [names.index(name) for name in foot if name in names]))
        if not len(mine):
            continue
        feet[mine] = True
        placed = np.einsum("pj,fjab,pb->fpa", weights[mine], skinning[..., :3, :], np.c_[points[mine], np.ones(len(mine))])
        lowest = placed[..., 1].min(axis=1)
        sole = placed[..., 1] <= lowest[:, None] + SOLE
        centre = np.einsum("fp,fpa->fa", sole, placed[..., [0, 2]]) / sole.sum(axis=1, keepdims=True)
        step = np.linalg.norm(np.diff(centre, axis=0), axis=1) * RATE if len(centre) > 1 else np.zeros(0)
        speed = np.minimum(np.r_[step[:1], step], np.r_[step, step[-1:]]) if len(step) else np.zeros(1)
        heights.append(lowest)
        speeds.append(speed)
    rest = np.flatnonzero(~feet)
    others = (np.einsum("pj,fjab,pb->fpa", weights[rest], skinning[..., 1:2, :], np.c_[points[rest], np.ones(len(rest))])
              [..., 0].min(axis=1) if len(rest) else np.full(len(local), np.inf))
    return np.array(heights).T.reshape(len(local), -1), np.array(speeds).T.reshape(len(local), -1), others


def standing_of(heights, speeds, others):
    """Each foot's stance (frames x feet) from `soles`' heights, speeds and other skin: its sole under STANCE_SPEED
    and STANCE_HIGH and no other skin under it (a body sitting or kneeling on its floor is carried there)."""
    return (speeds < STANCE_SPEED) & (heights < STANCE_HIGH) & (heights <= others[:, None])


def stood_smoothed(values):
    """A frame by frame move (`values`, m) smoothed as `stood` smooths its own: Whittaker's smoother, the move's squared
    second differences weighed so it passes up to STOOD_HZ."""
    bend = np.diff(np.eye(len(values)), 2, axis=0)
    smooth = (2.0 * np.sin(np.pi * STOOD_HZ / RATE)) ** -4
    return np.linalg.solve(np.eye(len(values)) + smooth * bend.T @ bend, np.asarray(values, dtype=float))


def stood_above(wanted, lowest):
    """`stood_smoothed`'s move (`wanted`, m a frame) as its least squares held so no foot goes under the floor (at most
    each frame's `lowest` sole, m): a foot landing heel first, sliding into the floor before Kimodo's contact holds it
    and so standing on no frame there, was left 3.7 mm under it by the standing foot's move (2026-11-15, camp's 1.0
    m/s walk, frames 68 and 139, its sim body 3.5 mm into its ground)."""
    from scipy.optimize import lsq_linear
    bend = np.diff(np.eye(len(wanted)), 2, axis=0)
    smooth = (2.0 * np.sin(np.pi * STOOD_HZ / RATE)) ** -4
    return lsq_linear(np.r_[np.eye(len(wanted)), np.sqrt(smooth) * bend], np.r_[wanted, np.zeros(len(bend))],
                      bounds=(-np.inf, np.asarray(lowest, dtype=float))).x


def stood(rig, local):
    """`local` with its travelling joint moved up or down frame by frame so its standing feet's soles rest on the
    bind's floor (y = 0): on every frame a foot stands (`soles` under STANCE_SPEED and STANCE_HIGH, and no other skin
    under it: a body sitting or kneeling on its floor is carried there, never pushed into it) the lowest
    standing sole is brought to it, a frame no foot stands on (a jump's flight) taking the move straight between its
    neighbours' (the first's or the last's beyond them), the whole smoothed (Whittaker's smoother: the move's squared
    second differences weighed so it passes up to STOOD_HZ), so it never leaves what its standing frames ask; where that
    move leaves any foot under the floor, the same least squares held so none is (`stood_above`).
    A frame's own rotations are never changed; a clip on which no foot stands is as it came."""
    heights, speeds, others = soles(rig, local)
    standing = standing_of(heights, speeds, others)
    on = standing.any(axis=1)
    if not on.any():
        return np.asarray(local, dtype=float)
    frames = np.arange(len(local))
    wanted = np.interp(frames, frames[on], np.where(standing, heights, np.inf).min(axis=1)[on])
    move = stood_smoothed(wanted)
    if (heights.min(axis=1) - move < -TOE_FLOOR).any():
        move = stood_above(wanted, heights.min(axis=1))
    moved = np.array(local, dtype=float)
    moved[:, played.TRAVELLING_JOINT, 1, 3] -= move
    return moved


def person_rig(rig, built):
    """The clips rig at a person's own build, as the people build plays its clips (`tools.characters.played`, the
    people route's one definition: prop_build.py's clip_world and floor_lift): the built body's bind and surface
    (rig.npz's moved mean surface), every clip's joint offsets the built ones and its travel (Hips) scaled by the built
    Hips' height over the rig's, every clip lifted so the standing clip's first frame puts the feet where the bind
    does; and that size. With no build, the rig's own bind is the build, size 1: its clips were posed on SOMA's
    zero-identity body, 7 cm shorter than the template its bind and surface are, and their own offsets floated its
    skin 26 to 57 mm over its ground (#70). Each clip's standing feet then stand on the bind's floor (`stood`):
    Kimodo's own clips float and sink theirs. (SCORE's original then runs Kimodo's foot correction on a clip with foot contacts:
    its feet on their contact frames held at the bind's own ankle and toe heights, so a longer leg meets the floor;
    the toes its toe pin carried under the floor with a foot pitched onto them bent back up (`toes_lifted`); and its
    standing feet stood on the bind's floor again (`stood`): a build's bind need not stand its own skin on its floor
    (2026-11-14: people-body-astronaut-made's heel 12 mm and toes 2.7 mm under it), so the bind's toe height the
    correction puts each toe at sank the standing skin 2.5 to 4.6 mm, the sim body 4 to 5.4 mm, past SUNK_MOST."""
    built, size, lift = played_build(rig, built)
    found = dict(rig, bind=np.asarray(built["bind"]), points=soles_drawn(rig, built))
    for key in [key for key in rig if key.startswith("clip_")]:
        clip = key[len("clip_"):]
        found[key] = stood(found, played.clip_local(rig, clip, built["offsets"], rig["parents"], size, lift))
    return found, size


def soles_drawn(rig, built):
    """The build's surface (rig.npz `source_points`: SOMA's mean skinned onto the bones placed in the drawn body) with
    each foot's skin under its ankle squeezed or stretched up and down so its lowest point stands where the drawn
    body's foot (rig.npz `points`, more than half its weight on that foot's joints) stands at the bind; skin at and
    over the ankle as it was. SOMA's mean foot is deeper under its ankle than a made one: the stairwell's woman_stair's
    heels 1.7 and 1.9 cm under her drawn soles, so her skin stood on her treads and her dressed feet over them, 1.5 cm
    on her planted frames' median (2026-11-19). A build with no drawn body (none taken) is left as it is."""
    points = np.array(built["source_points"], dtype=float)
    if "points" not in built or "weights" not in built:
        return points
    names = [str(name) for name in rig["names"]]
    weights, bind = np.asarray(rig["weights"], dtype=float), np.asarray(built["bind"], dtype=float)
    drawn, drawn_weights = np.asarray(built["points"], dtype=float), np.asarray(built["weights"], dtype=float)
    for foot, leg in zip(FEET, LEGS):
        if foot[0] not in names:
            continue
        chain = [names.index(name) for name in foot if name in names]
        ankle = bind[names.index(foot[0]), 1, 3]
        mine, theirs = weights[:, chain].sum(axis=1) > 0.5, drawn_weights[:, chain].sum(axis=1) > 0.5
        if not mine.any() or not theirs.any():
            continue
        lowest, drawn_lowest = points[mine, 1].min(), drawn[theirs, 1].min()
        if max(lowest, drawn_lowest) >= ankle:
            continue
        around = [names.index(name) for name in (*foot, leg[1]) if name in names]  # the foot and its shin
        under = (weights[:, around].sum(axis=1) > 0.5) & (points[:, 1] < ankle)
        points[under, 1] = ankle - (ankle - points[under, 1]) * (ankle - drawn_lowest) / (ankle - lowest)
    return points


def segments_of(rig):
    """The rig's segment joints (indices) and, for each rig joint, the segment that carries it (its nearest kept
    joint up the tree; the root's children carry the root)."""
    names, parents = [str(name) for name in rig["names"]], rig["parents"]
    kept = [joint for joint, name in enumerate(names) if name not in NOT_SEGMENTS]

    def carrier(joint):
        while joint >= 0 and joint not in kept:
            joint = parents[joint]
        return joint

    carriers = [carrier(joint) for joint in range(len(names))]
    top = next(joint for joint in kept if carrier(parents[joint]) < 0)
    return kept, [top if found < 0 else found for found in carriers]


def standing_height(rig):
    """The rig's own standing height at its bind pose (metres, its surface's top over its lowest point)."""
    points = np.asarray(rig["points"])
    return float(points[:, 1].max() - points[:, 1].min())
