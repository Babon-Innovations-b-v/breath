"""Copied from SCORE's `tools/characters/maker/prop_rig.py` at 6e292caf7 (#254): only what BREATH reaches (FEET_SHARE,
HEAD_TOP_SHARE, RigError, SAMPLES, SIDES, SLICE, cotangent_laplacian, crotch_of, decimated, edge_graph, landmarks,
levelled, limb, limb_labels, sampled, skinned_source, slices, stood, transferred, welded). SCORE keeps the original; a
fix is made there and copied here.

Its docstring there:

SOMA-X's skeleton placed inside a Pixal3D person and its skin weights moved onto the mesh: the prop route's rig
(owner, 2026-10-10: "soma is for the rig, not the mesh"). Plain CPU geometry on meshes on disk (numpy, scipy,
trimesh); no model runs, and no SOMA or SAM 3D Body surface is ever drawn or shapes the mesh.

    ~/.farm-factory-props/env/bin/python tools/characters/maker/prop_rig.py <mesh.glb> <rig.npz> <out folder>
        [--size 1.0]

`rig.npz` is prop_skeleton.py's (the mean skeleton's kept joints at their bind pose, the mean surface with its
weights). The steps:

1. The mesh is stood in the skeleton's frame: up +y, its widest spread across the floor along x, facing +z with +x
   its left (the way the toes point decides front), its soles on the floor, centred on its chest, as tall as the mean
   body times `--size` (the look's `scale`).
2. Both bodies are measured the same way (`landmarks`): horizontal slices 1 cm apart, each cut into its separate
   pieces on a 1.5 cm grid; the crotch is where the two legs meet, the armpit where the arms leave the torso; each
   arm's and leg's axis is a line through its slices' centres; the torso's centre at every height. A mesh whose legs
   or arms never separate is refused; legs a skirt or a dress joins from under a quarter of the height up are found
   under its hem (`crotch_of`). Clothes move the crotch and the armpit (a suit's crotch hangs low, its full
   sleeves leave the torso low: on the player's work suit 35 % and 62 % of his height against the mean body's 40 % and
   72 %), so they only find the limbs; they never set a joint's height.
3. Every joint is placed (`placed`): the trunk's at the mean body's height times `--size`, centred in the torso's
   slice there (the shoulders and hips too); the knee and ankle, the elbow and wrist down their limb's
   axis at the mean bone's length times `--size`; the toes turned with the leg. The bind pose keeps the mean
   skeleton's rotations, each limb joint's turned onto its placed bone, so the mesh is bound where it stands and
   Kimodo's clips (rotations against the parents) play on bones of the mean lengths times the size.
4. The weights (Robust Skin Weights Transfer via Weight Inpainting, Abdrashitov, Raichstat, Monsen and Hill, SIGGRAPH
   Asia 2023 Technical Communications; reference code github.com/rin-23/RobustSkinWeightsTransferCode, MIT, Copyright
   (c) 2024 Rinat Abdrashitov; ported here with trimesh and scipy in place of libigl, whose bindings carry GPL-3.0):
   the mean surface moved onto the fitted skeleton by its own weights (`skinned_source`) is the source; a mesh vertex copies the source's weights where the closest source point lies within MATCH_DISTANCE and
   its normal within MATCH_DEGREES (an arm or leg vertex only from its own limb's source triangles); the rest is
   inpainted (the weights minimising the squared Laplacian energy with the matched ones fixed), then smoothed
   SMOOTH_STEPS times at SMOOTH_ALPHA within MATCH_DISTANCE of the unmatched ones. Loose cloth between the legs takes
   a blend of both instead of jumping to the nearer leg. A limb vertex keeps only its limb's joints and the joint above
   (the shoulder or the hips) at the end.

Writes rig.npz into the out folder (the joints' names, parents, fitted bind 4x4s and offsets against their parents,
the mesh's points and faces in the skeleton's frame, its weights, the moved mean surface, the frame's turn and
scale) and rig.json (the landmarks of both bodies, the joints' places, the share matched, and each limb's turn).
"""
import numpy as np
import trimesh
from scipy import ndimage, sparse
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree


SLICE = 0.01
GRID = 0.015
MATCH_DISTANCE = 0.08
MATCH_DEGREES = 45.0
SMOOTH_STEPS = 10
SMOOTH_ALPHA = 0.2
SAMPLES = 200000
# The share of a limb's slices left off at each end before its axis is fitted.
AXIS_TRIM = 0.15
# The slices the torso's centre is a running median over.
CENTRE_SLICES = 9
# The torso's slices start this far over the crotch.
TORSO_ABOVE = 0.03
SIDES = {"Left": 1.0, "Right": -1.0}
# The legs' run is looked for from this share of the height up; where a skirt or a dress hangs over it, from SHIN_LOW
# (the legs' axes are laid from there up), the run at least LEG_RUN_LEAST of the height long.
CROTCH_LOW = 0.25
SHIN_LOW = 0.12
LEG_RUN_LEAST = 0.04
# A slice's two largest pieces are the legs when the smaller has at least this share of the larger's points.
LEG_LIKENESS = 0.4
# Where the figure is centred: its chest, this share of the way up (above the hands, the arms held out either side).
CHEST_SHARE = 0.72
# Levelling (`levelled`): the feet are the lowest share of the height, the head's top the highest; two rounds settle it
# to under 0.1 degree on the player.
FEET_SHARE = 0.08
HEAD_TOP_SHARE = 0.06
LEVEL_ROUNDS = 2
# `decimated` tightens its share this many times when the kept borders leave it over the target.
DECIMATE_ROUNDS = 4
# A part whose thinning folds an edge is thinned again this many times, each at this share of the last reduction.
FOLD_RETRIES = 6
FOLD_EASING = 0.8
ARM = ("Arm", "ForeArm", "Hand")
LEG = ("Leg", "Shin", "Foot", "ToeBase", "ToeEnd")


class RigError(ValueError):
    """A mesh the skeleton cannot be placed in."""


def welded(mesh):
    """The mesh with coinciding vertices joined (Pixal3D repeats every vertex along its blocks' seams)."""
    rounded = np.round(mesh.vertices, 6)
    _, first, inverse = np.unique(rounded, axis=0, return_index=True, return_inverse=True)
    return trimesh.Trimesh(mesh.vertices[first], inverse.reshape(-1)[mesh.faces], process=False)


def stood(points, height):
    """The turn and scale that stand a person mesh in the skeleton's frame, as (turn 3x3, scale, shift): its widest
    spread across the floor (the arms held out, the A-pose) along x, front +z (where the toes point), soles at y 0,
    centred over the chest, `height` tall."""
    turn = across_x(points)
    turned = points @ turn.T
    if toes_forward(turned) < 0:
        turn = np.diag([-1.0, 1.0, -1.0]) @ turn
        turned = points @ turn.T
    for _ in range(LEVEL_ROUNDS):
        turn = levelled(turned) @ turn
        turned = points @ turn.T
    scale = height / float(turned[:, 1].max() - turned[:, 1].min())
    turned = turned * scale
    chest = turned[:, 1].min() + CHEST_SHARE * (turned[:, 1].max() - turned[:, 1].min())
    middle = turned[np.abs(turned[:, 1] - chest) < 0.02]
    shift = np.array([-np.median(middle[:, 0]), -turned[:, 1].min(), -np.median(middle[:, 2])])
    return turn, scale, shift


def levelled(points):
    """The turn about the front axis (z) that stands the top of the head over the middle of the two feet: Pixal3D's
    finished player leant 7.5 degrees to his right, his head 8.7 cm off his hips and his feet 28 and 3 cm left of the
    middle (review, 2026-10-10). The feet are the lowest FEET_SHARE of the height, cut in two at the widest gap
    across."""
    low, high = points[:, 1].min(), points[:, 1].max()
    feet = points[points[:, 1] < low + FEET_SHARE * (high - low)]
    across = np.sort(feet[:, 0])
    cut = across[np.argmax(np.diff(across))]
    middle = (feet[feet[:, 0] <= cut].mean(0) + feet[feet[:, 0] > cut].mean(0)) / 2
    head = points[points[:, 1] > high - HEAD_TOP_SHARE * (high - low)].mean(0)
    angle = np.arctan2(head[0] - middle[0], head[1] - middle[1])
    cosine, sine = np.cos(angle), np.sin(angle)
    return np.array([[cosine, -sine, 0.0], [sine, cosine, 0.0], [0.0, 0.0, 1.0]])


def across_x(points):
    """The turn about the up axis that lays the points' widest spread across the floor along x."""
    flat = points[:, [0, 2]] - points[:, [0, 2]].mean(0)
    widest = np.linalg.eigh(flat.T @ flat)[1][:, -1]
    angle = np.arctan2(widest[1], widest[0])
    cosine, sine = np.cos(angle), np.sin(angle)
    return np.array([[cosine, 0.0, sine], [0.0, 1.0, 0.0], [-sine, 0.0, cosine]])


def toes_forward(points):
    """The sign along z the feet point: the lowest 4 % of the body against the 10 to 20 % band above it."""
    low, high = points[:, 1].min(), points[:, 1].max()
    share = (points[:, 1] - low) / (high - low)
    return float(np.sign(points[share < 0.04, 2].mean() - points[(share > 0.1) & (share < 0.2), 2].mean()) or 1.0)


def pieces(points):
    """A slice's separate pieces on a GRID raster (8-connected after one cell of growth): each as (its points' indices
    into `points`, centre x, centre z, x low, x high)."""
    cells = np.floor((points[:, [0, 2]] - points[:, [0, 2]].min(0)) / GRID).astype(int) + 1
    occupied = np.zeros(cells.max(0) + 2, bool)
    occupied[cells[:, 0], cells[:, 1]] = True
    grown = ndimage.binary_dilation(occupied, structure=np.ones((3, 3)))
    labelled, _ = ndimage.label(grown, structure=np.ones((3, 3)))
    label = labelled[cells[:, 0], cells[:, 1]]
    found = []
    for number in np.unique(label):
        mine = np.flatnonzero(label == number)
        found.append((mine, float(points[mine, 0].mean()), float(points[mine, 2].mean()),
                      float(points[mine, 0].min()), float(points[mine, 0].max())))
    return found


def slices(points):
    """Every slice's height and pieces, from the floor up."""
    heights = np.arange(points[:, 1].min() + SLICE, points[:, 1].max(), SLICE)
    found = []
    for height in heights:
        index = np.flatnonzero(np.abs(points[:, 1] - height) < SLICE / 2)
        if len(index) >= 3:
            found.append((float(height), [(index[mine], *rest) for mine, *rest in pieces(points[index])]))
    return found


def legs_of(cut, height):
    """The slice's two legs: its two largest pieces when they are alike in size (the smaller at least LEG_LIKENESS of
    the larger) and within a quarter of the height of each other, (left, right) by x; else None."""
    largest = sorted(cut, key=lambda piece: -len(piece[0]))[:2]
    if len(largest) < 2 or len(largest[1][0]) < LEG_LIKENESS * len(largest[0][0]) \
            or abs(largest[0][1] - largest[1][1]) > 0.25 * height:
        return None
    return tuple(sorted(largest, key=lambda piece: -piece[1]))


def arms_of(cut):
    """The slice's torso (its largest piece) and an arm on each side of it, or None."""
    torso = max(cut, key=lambda piece: len(piece[0]))
    left = [piece for piece in cut if piece[3] > torso[4]]
    right = [piece for piece in cut if piece[4] < torso[3]]
    if not left or not right:
        return None
    return torso, max(left, key=lambda piece: len(piece[0])), max(right, key=lambda piece: len(piece[0]))


def legs_run_top(cuts, height, low):
    """The highest slice of the run of slices from `low` of the height up whose legs stand apart, or None when they do
    not stand apart at its first slice."""
    found = None
    for level, cut in cuts:
        if level < low * height:
            continue
        if legs_of(cut, height) is None:
            break
        found = level
    return found


def crotch_of(cuts, height):
    """The top of the legs: the highest slice of the run of slices from a quarter of the height up whose legs stand
    apart; where a skirt or a dress hangs over them there (woman_stair's skirt to a fifth of her height, 2026-11-08),
    the top of the run from SHIN_LOW up, its hem, when that run is at least LEG_RUN_LEAST of the height long. The legs'
    axes are their slices' under it, and no joint's height is set by it (the header's step 2)."""
    found = legs_run_top(cuts, height, CROTCH_LOW)
    if found is not None:
        return found
    hem = legs_run_top(cuts, height, SHIN_LOW)
    if hem is not None and hem - SHIN_LOW * height >= LEG_RUN_LEAST * height:
        return hem
    raise RigError("the legs never stand apart: refused before the split" + (
        "" if hem is None else f" (under a skirt or dress only from {SHIN_LOW:.0%} to {hem / height:.0%} of the "
                               f"height, under {LEG_RUN_LEAST:.0%} of it to lay their axes by)"))


def armpit_of(cuts, crotch, height):
    """The highest slice under 85 % of the height whose arms stand apart from the torso."""
    for level, cut in reversed(cuts):
        if crotch < level < 0.85 * height and arms_of(cut) is not None:
            return level
    raise RigError("the arms never stand apart from the torso: refused before the split")


def axis_through(centres):
    """A line through points: its middle and its unit direction (largest spread), pointing down."""
    middle = centres.mean(0)
    direction = np.linalg.svd(centres - middle)[2][0]
    return middle, direction if direction[1] < 0 else -direction


def limb(points, centres, members, start_height):
    """A limb's axis from its slices' centres (the middle of the run: AXIS_TRIM of it left off at each end, where the
    limb's end and its join to the trunk pull the centres off its line): its point at `start_height`, its direction (down), its length to the
    farthest of its points along it and its median radius."""
    centres = np.array(centres)
    trim = int(len(centres) * AXIS_TRIM)
    middle, direction = axis_through(centres[trim:len(centres) - trim] if len(centres) - 2 * trim >= 3 else centres)
    start = middle + direction * (start_height - middle[1]) / direction[1]
    offsets = points[members] - start
    along = offsets @ direction
    across = np.linalg.norm(offsets - along[:, None] * direction, axis=1)
    return {"start": start, "direction": direction, "length": float(along.max()), "radius": float(np.median(across))}


def limb_slices(cuts, low, high, pick):
    """Each slice's piece `pick` chooses between heights `low` and `high`: their centres and points."""
    centres, members = [], []
    for level, cut in cuts:
        if low <= level <= high:
            piece = pick(cut)
            if piece is not None:
                centres.append((piece[1], level, piece[2]))
                members.append(piece[0])
    return centres, np.concatenate(members) if members else np.zeros(0, int)


def torso_profile(points, cuts, crotch):
    """The torso's centre x and z, width and depth at each slice from TORSO_ABOVE over the crotch up (the slice's
    largest piece; at the crotch itself that is still one leg). The centre is the middle of the piece's points within
    half the torso's median width of the run's median centre, then a running median over CENTRE_SLICES: where an arm
    touches the torso the slice's piece takes it in, and its plain middle moved aside (the player's at 1.11 m by
    11 cm, over several slices)."""
    torsos = []
    for level, cut in cuts:
        if level >= crotch + TORSO_ABOVE:
            torsos.append((level, points[max(cut, key=lambda piece: len(piece[0]))[0]]))
    middle_x = np.median([np.median(mine[:, 0]) for _, mine in torsos])
    half = np.median([np.ptp(mine[:, 0]) for _, mine in torsos]) / 2
    rows = []
    for level, mine in torsos:
        core = mine[np.abs(mine[:, 0] - middle_x) <= half]
        core = core if len(core) else mine
        rows.append((level, core[:, 0].mean(), core[:, 2].mean(), np.ptp(mine[:, 0]), np.ptp(mine[:, 2])))
    rows = np.array(rows)
    rows[:, 1:3] = ndimage.median_filter(rows[:, 1:3], size=(CENTRE_SLICES, 1), mode="nearest")
    return rows


def landmarks(points):
    """The body's landmarks (step 2 of the header), from surface points in the skeleton's frame."""
    height = float(points[:, 1].max())
    cuts = slices(points)
    crotch = crotch_of(cuts, height)
    armpit = armpit_of(cuts, crotch, height)
    found = {"height": height, "crotch": crotch, "armpit": armpit,
             "torso": torso_profile(points, cuts, crotch), "samples": points,
             "limbs": limb_labels(points, cuts, crotch, armpit, height)}
    for side, sign in SIDES.items():
        index = 0 if sign > 0 else 1
        centres, members = limb_slices(cuts, SHIN_LOW * height, crotch,
                                       lambda cut, index=index: (legs_of(cut, height) or (None, None))[index])
        found[side + "Leg"] = limb(points, centres, members, crotch)
        centres, members = limb_slices(cuts, 0.0, armpit,
                                       lambda cut, index=index: (arms_of(cut) or (None, None, None))[1 + index])
        found[side + "Arm"] = limb(points, centres, members, armpit)
    return found


def skinned_source(points, weights, bind, fitted):
    """The mean surface moved onto the fitted skeleton by its own weights (linear blend skinning): the source the
    weights are moved from, never drawn."""
    moves = fitted @ np.linalg.inv(bind)
    homogeneous = np.concatenate([points, np.ones((len(points), 1))], axis=1)
    return np.einsum("pj,jab,pb->pa", weights, moves, homogeneous)[:, :3]


def cotangent_laplacian(points, faces):
    """The cotangent Laplacian (negative semi-definite, as libigl's cotmatrix) and the lumped mass (a third of each
    triangle's area to each corner)."""
    corners = points[faces]
    rows, columns, values = [], [], []
    for corner in range(3):
        first, second = (corner + 1) % 3, (corner + 2) % 3
        edge_a = corners[:, first] - corners[:, corner]
        edge_b = corners[:, second] - corners[:, corner]
        cross = np.linalg.norm(np.cross(edge_a, edge_b), axis=1)
        cotangent = (edge_a * edge_b).sum(1) / np.maximum(cross, 1e-12)
        half = np.clip(cotangent, -1e3, 1e3) / 2
        rows += [faces[:, first], faces[:, second]]
        columns += [faces[:, second], faces[:, first]]
        values += [half, half]
    count = len(points)
    off = sparse.csr_matrix((np.concatenate(values), (np.concatenate(rows), np.concatenate(columns))),
                            shape=(count, count))
    laplacian = off - sparse.diags(np.asarray(off.sum(1)).ravel())
    area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1) / 2
    mass = np.zeros(count)
    for corner in range(3):
        np.add.at(mass, faces[:, corner], area / 3)
    return laplacian.tocsr(), np.maximum(mass, 1e-12)


def closest_on(source, points):
    """The closest place on `source` to each point: its triangle, its barycentric shares and its squared distance."""
    nearest, distance, triangle = trimesh.proximity.closest_point(source, points)
    shares = trimesh.triangles.points_to_barycentric(source.triangles[triangle], nearest)
    shares = np.clip(shares, 0.0, None)
    return triangle, shares / shares.sum(1, keepdims=True), distance ** 2


def matched(source, source_weights, points, normals, distance, degrees):
    """RSWT's matches: each point's weights interpolated at its closest source place, and whether that place lies
    within `distance` with its normal within `degrees` of the point's."""
    triangle, shares, squared = closest_on(source, points)
    corners = source.faces[triangle]
    weights = np.einsum("pc,pcj->pj", shares, source_weights[corners])
    source_normals = np.einsum("pc,pcd->pd", shares, source.vertex_normals[corners])
    source_normals /= np.maximum(np.linalg.norm(source_normals, axis=1, keepdims=True), 1e-12)
    cosine = np.clip((source_normals * normals).sum(1), -1.0, 1.0)
    good = (squared <= distance ** 2) & (np.degrees(np.arccos(cosine)) <= degrees)
    return weights, good


def inpainted(points, faces, weights, known):
    """RSWT's inpainting: the weights of the unknown vertices minimising trace(W^T Q W), Q = -L + L M^-1 L, the known
    ones fixed. A piece of the mesh with no known vertex keeps its copied weights."""
    laplacian, mass = cotangent_laplacian(points, faces)
    laplacian = 2 * laplacian
    system = (-laplacian + laplacian @ sparse.diags(1 / mass) @ laplacian).tocsc()
    count, label = connected_components(abs(laplacian) > 0, directed=False)
    solvable = ~known & np.isin(label, np.unique(label[known]))
    unknown = np.flatnonzero(solvable)
    fixed = np.flatnonzero(known)
    out = weights.copy()
    if len(unknown):
        inner = system[unknown][:, unknown] + sparse.identity(len(unknown)) * 1e-10
        out[unknown] = splu(inner.tocsc()).solve(-(system[unknown][:, fixed] @ weights[fixed]))
    return out


def edge_graph(points, faces):
    """The mesh's edges as a symmetric sparse graph weighted by length."""
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    lengths = np.linalg.norm(points[edges[:, 0]] - points[edges[:, 1]], axis=1)
    graph = sparse.csr_matrix((lengths, (edges[:, 0], edges[:, 1])), shape=(len(points),) * 2)
    return graph.maximum(graph.T)


def smoothed(points, faces, weights, known, distance):
    """RSWT's smoothing: SMOOTH_STEPS rounds of each vertex moving SMOOTH_ALPHA towards its neighbours' mean, on the
    unknown vertices and every vertex within `distance` of one over the surface's edges."""
    graph = edge_graph(points, faces)
    reach = dijkstra(graph, indices=np.flatnonzero(~known), limit=distance, min_only=True) \
        if (~known).any() else np.full(len(points), np.inf)
    smooth = np.isfinite(reach)
    neighbours = (graph > 0).astype(float)
    neighbours = sparse.diags(1 / np.maximum(np.asarray(neighbours.sum(1)).ravel(), 1)) @ neighbours
    out = weights.copy()
    for _ in range(SMOOTH_STEPS):
        mean = neighbours @ out
        out[smooth] = (1 - SMOOTH_ALPHA) * out[smooth] + SMOOTH_ALPHA * mean[smooth]
    return out, smooth


def limb_labels(points, cuts, crotch, armpit, height):
    """Each surface point's limb ("LeftArm", ..., or "" for the trunk) from the slices' pieces: under the crotch the
    two legs and any piece beyond them (a hand hanging low), between the crotch and the armpit the pieces either side
    of the torso."""
    found = np.full(len(points), "", dtype=object)
    for level, cut in cuts:
        if level < crotch:
            legs = legs_of(cut, height)
            if legs is None:
                continue
            for side, leg in zip(SIDES, legs):
                found[leg[0]] = side + "Leg"
            for piece in cut:
                if piece[3] > legs[0][4]:
                    found[piece[0]] = "LeftArm"
                elif piece[4] < legs[1][3]:
                    found[piece[0]] = "RightArm"
        elif level <= armpit:
            parts = arms_of(cut)
            if parts is None:
                continue
            for piece in cut:
                if piece[3] > parts[0][4]:
                    found[piece[0]] = "LeftArm"
                elif piece[4] < parts[0][3]:
                    found[piece[0]] = "RightArm"
    return found


def limb_of_vertices(vertices, samples, labels, votes=8):
    """Each vertex's limb: the most common among its `votes` nearest labelled surface samples."""
    _, nearest = cKDTree(samples).query(vertices, k=votes)
    names, coded = np.unique(labels, return_inverse=True)
    coded = coded.reshape(labels.shape)[nearest]
    counts = np.stack([(coded == number).sum(1) for number in range(len(names))], axis=1)
    return names[counts.argmax(1)]


def allowed_joints(names, limb_name):
    """The joints a limb's vertex may hang from: its own chain and the joint it hangs from (shoulder or hips)."""
    side = limb_name[:-3]
    chain = ARM if limb_name.endswith("Arm") else LEG
    above = "Shoulder" if limb_name.endswith("Arm") else None
    allowed = [side + joint for joint in chain] + ([side + above] if above else ["Hips"])
    return np.isin(names, allowed)


def transferred(source, source_weights, mesh, names, fit, distance=MATCH_DISTANCE, degrees=MATCH_DEGREES):
    """RSWT onto the mesh with each limb's vertices matched only on its limb's source triangles: (weights, the
    share matched, the share smoothed)."""
    points, faces = mesh.vertices, mesh.faces
    limbs = limb_of_vertices(points, fit["samples"], fit["limbs"])
    weights, good = matched(source, source_weights, points, mesh.vertex_normals, distance, degrees)
    owner = source_weights.argmax(1)
    for limb_name in [name for name in np.unique(limbs) if name]:
        mine = limbs == limb_name
        keep = np.isin(owner, np.flatnonzero(allowed_joints(names, limb_name)))
        piece = trimesh.Trimesh(source.vertices, source.faces[keep[source.faces].all(1)], process=False)
        weights[mine], good[mine] = matched(piece, source_weights, points[mine], mesh.vertex_normals[mine], distance,
                                            degrees)
    filled = inpainted(points, faces, weights, good)
    filled, smooth = smoothed(points, faces, filled, good, distance)
    filled = np.clip(filled, 0.0, None)
    for limb_name in [name for name in np.unique(limbs) if name]:
        filled[np.ix_(limbs == limb_name, ~allowed_joints(names, limb_name))] = 0.0
    lost = filled.sum(1) <= 1e-9
    filled[lost] = weights[lost]
    return filled / filled.sum(1, keepdims=True), float(good.mean()), float(smooth.mean())


def sampled(mesh, count=SAMPLES, seed=0):
    """Surface points, seeded (trimesh ignores numpy's global seed)."""
    return trimesh.sample.sample_surface(mesh, count, seed=seed)[0]


def thinned_part(points, faces, reduction):
    """One part thinned with its border kept; thinned less, in steps, where the thinning folds an edge into three
    triangles (one on Nev's suit left her surface open to the inside test), and left whole if it still does."""
    import fast_simplification
    for _ in range(FOLD_RETRIES):
        thin_points, thin_faces = fast_simplification.simplify(points, faces, target_reduction=reduction,
                                                               preserve_border=True)
        edges = np.sort(np.concatenate([thin_faces[:, [0, 1]], thin_faces[:, [1, 2]], thin_faces[:, [2, 0]]]), 1)
        if np.unique(edges, axis=0, return_counts=True)[1].max() <= 2:
            return thin_points, thin_faces
        reduction *= FOLD_EASING
    return points, faces


def decimated(mesh, part_of, target):
    """The mesh thinned to about `target` triangles part by part, each part's border kept as it is
    (fast-simplification's preserve_border, MIT), so the parts still meet edge to edge and weld back into one surface:
    the thinned mesh and each of its faces' part. The shipped player's outfit is 29,849 triangles; Pixal3D's finished
    take is 40,000 (review, 2026-10-10)."""
    parts = np.unique(part_of)
    reduction = max(0.0, 1.0 - target / len(mesh.faces))
    for _ in range(DECIMATE_ROUNDS):
        points, faces, labels = [], [], []
        offset = 0
        for part in parts:
            used, renumbered = np.unique(mesh.faces[part_of == part], return_inverse=True)
            thin_points, thin_faces = thinned_part(mesh.vertices[used], renumbered.reshape(-1, 3), reduction)
            points.append(thin_points)
            faces.append(thin_faces + offset)
            labels.append(np.full(len(thin_faces), part))
            offset += len(thin_points)
        count = sum(len(item) for item in faces)
        if count <= target:
            break
        reduction = 1.0 - (1.0 - reduction) * target / count
    joined = welded(trimesh.Trimesh(np.concatenate(points), np.concatenate(faces), process=False))
    labels = np.concatenate(labels)
    # A fold the thinning leaves (a triangle and its mirror on the same three points; one on the player's boot) is
    # taken out whole, so the surface stays closed and two-sided nowhere.
    _, inverse, counts = np.unique(np.sort(joined.faces, axis=1), axis=0, return_inverse=True, return_counts=True)
    single = counts[inverse.reshape(-1)] == 1
    return trimesh.Trimesh(joined.vertices, joined.faces[single], process=False), labels[single]
