"""Copied from SCORE's `tools/characters/maker/pokes.py` at 6e292caf7 (#254): only what BREATH reaches (self_crossings).
SCORE keeps the original; a fix is made there and copied here.

Its docstring there:

The prop route's per-frame poke check of a built person: what shows through what, in every frame of every clip,
read from the built glTF as the engine skins it (people/joins.py's reader). Measures; it does not judge by eye.

    ~/.farm-factory-props/env/bin/python tools/characters/maker/pokes.py <body.glb> --out <pokes.json> [--every 1]
        [--against <the shipped body's pokes.json>]

- tuck_out_mm: each tuck (a band run on under a garment from a skin part, a boot or a mitt, tucks.py; its points from
  the material's `tuck_from`) point's distance outside the person's closed surface (every surface but the bands,
  welded back into the one watertight Pixal3D mesh they were cut from, in the frame's pose): a tuck showing through
  its sleeve, collar or trouser leg. Signed by the nearest face's normal instead, a band under a sleeve next to the
  bent wrist read out where the nearest face was the hand's own; by the nearest garment point's averaged normal, a
  collar's rim read a tuck under it as 2 cm out. Per clip the worst frame and how many frames have a point over POKE_MM.
- cloth_crossings: how many garment edges pass through a garment triangle they share no corner with
  (self_crossings, the garment parts welded where their borders meet), in the bind pose and in every `--every`-th frame (every CROSSING_EVERY-th by
  default): cloth gone through cloth. A Pixal3D surface may cross itself at rest; a frame is counted as poking where
  it crosses more than the rest does.
- rigid_stretch: each hard part's own edges (boots, belt, buckle, helmet, pack: role "hard", its tuck left out) at
  their longest against the bind pose, per clip the worst frame's largest ratio: a hard part riding one joint stays at
  1.0; the gate is RIGID_MOST (plan step 3; the review found the boots at 6.7 and 8.2, 2026-10-10). Only edges whose
  both ends ride one joint are rigid; a boot's shaft graded from its foot onto its shin (route_build.shafted) bends.
- flex_stretch: the same for a hard part's graded edges (an end on more than one joint), held to FLEX_MOST: a fan of
  85 degrees round the ankle (route_build's 5 to 90) bending with a foot pointed 61 degrees stretches its outer
  edges about 1 + 61/85 = 1.72 times, the front of a boot's ankle crease (owner, 2026-10-27: a boot's shaft bends).
- A settled body's garments carry morph targets keyed per clip (the people route's correctives, route_build.py); every frame is posed with them, as
  the engine plays it.
- A body built by the shipped route (no roles in its materials) is read the same way, its garments by joins.py's names
  and no tucks, so a candidate's crossings can be set beside the shipped body's.
- verdict: pass when no frame has a tuck point over POKE_MM outside, and (with `--against`, the shipped body's record)
  no clip's garments cross more often than the shipped body's in the same clip; without it, than at rest. The shipped
  player's garments cross 4,427 times at rest and 5,443 in a median clip's worst frame (its pockets and patches lie
  through its cloth), so "no more than at rest" fails every body; the shipped record is the bar.
"""
import numpy as np
from scipy.spatial import cKDTree


def crossing_pairs(points, faces, edges, edge_index, face_index):
    """Of candidate (edge, triangle) pairs sharing no corner, the edges that pass through their triangle
    (Moller-Trumbore with the segment's own length)."""
    apart = ~(faces[face_index] == edges[edge_index, :1]).any(axis=1) & \
        ~(faces[face_index] == edges[edge_index, 1:]).any(axis=1)
    edge_index, face_index = edge_index[apart], face_index[apart]
    start, direction = points[edges[edge_index, 0]], points[edges[edge_index, 1]] - points[edges[edge_index, 0]]
    first, second, third = (points[faces[face_index, corner]] for corner in range(3))
    side_one, side_two = second - first, third - first
    across = np.cross(direction, side_two)
    determinant = np.einsum("ij,ij->i", side_one, across)
    usable = np.abs(determinant) > 1e-12
    inverse = np.where(usable, 1.0 / np.where(usable, determinant, 1.0), 0.0)
    offset = start - first
    along_one = np.einsum("ij,ij->i", offset, across) * inverse
    turned = np.cross(offset, side_one)
    along_two = np.einsum("ij,ij->i", direction, turned) * inverse
    along_edge = np.einsum("ij,ij->i", side_two, turned) * inverse
    hit = usable & (along_one >= 0) & (along_two >= 0) & (along_one + along_two <= 1) & (along_edge >= 0) & \
        (along_edge <= 1)
    return edge_index[hit]


def self_crossings(points, faces, chunk=4096):
    """How many cloth edges pass through a cloth triangle they share no corner with: cloth gone through cloth, which
    GarmentCode's Warp drapes keep at 0. A triangle can only be crossed by an edge whose middle lies within the
    triangle's radius plus half the edge's length of its centre; candidates are found that way, a chunk of edges at a
    time."""
    edges = np.unique(np.sort(faces[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1), axis=0)
    return edge_crossings(points, faces, edges, chunk)


def edge_crossings(points, faces, edges, chunk=4096):
    """How many of `edges` pass through a triangle of `faces` they share no corner with (self_crossings' search, for
    any edges)."""
    corners = points[faces]
    centres = corners.mean(axis=1)
    radii = np.linalg.norm(corners - centres[:, None], axis=2).max(axis=1)
    middles = 0.5 * (points[edges[:, 0]] + points[edges[:, 1]])
    halves = 0.5 * np.linalg.norm(points[edges[:, 0]] - points[edges[:, 1]], axis=1)
    crossed = []
    for size in np.unique(np.ceil(np.log2(np.maximum(radii, 1e-9)))):
        group = np.flatnonzero(np.ceil(np.log2(np.maximum(radii, 1e-9))) == size)
        group_tree = cKDTree(centres[group])
        for begin in range(0, len(edges), chunk):
            rows = np.arange(begin, min(begin + chunk, len(edges)))
            near = group_tree.query_ball_point(middles[rows], halves[rows] + 2.0 ** size)
            counts = [len(found) for found in near]
            if not sum(counts):
                continue
            edge_index = np.repeat(rows, counts)
            face_index = group[np.concatenate([np.asarray(found, dtype=np.int64) for found in near])]
            crossed.append(crossing_pairs(points, faces, edges, edge_index, face_index))
    return int(len(np.unique(np.concatenate(crossed)))) if crossed else 0
