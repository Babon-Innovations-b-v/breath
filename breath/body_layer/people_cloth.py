"""Copied from SCORE's `score/stages/people_cloth/__init__.py` at 6e292caf7 (#254): only what BREATH reaches (depths,
material_of, skinned, stretches). SCORE keeps the original; a fix is made there and copied here.

Its docstring there:

The people cloth stage (experimental; owner 2026-10-27, "bring back", PRD #56): row `people-cloth@<place>`, each
character's loose garment parts simulated as cloth on Newton's VBD solver against its sim body (sim-body@<place>),
for a place whose design shows people. The owner retired Newton's drapes on 2026-10-10 (GarmentCode patterns sewn and
settled on a still body, then baked: their silhouette failed against the reference and a coat blew up); this is not
that: the built, dressed garment stays as it is, and only its loose cloth moves, riding a moving body.

    make     for each sim body of sim-body's run whose cast look has a dressed body (people-dress-<look>, its optional
             reads, as the characters layer reads them) and a built one (people-body-<look>: its rig.npz), each garment
             part of the dressed body.glb (material role `garment`, the far body left out) with loose points its faces
             draw: a point is loose where the shell gate calls it loose cloth (people_bodies/bodies.py: its rig point's
             offset off the fitted SOMA shell over OFFSET_MOST, an edge, hem or cap the shell could not follow) and hung
             on the body by an edge (free_points); every other point of the part rides the skin. The person's skeleton
             plays the sim body's run: each segment turned against its parent as the sim turned it, on the person's own
             bones (the asset's way of playing a clip), and the part is skinned on it (its glTF joints and weights); the
             body surface under the clothes (rig.npz's source surface, the clips rig's weights) is cut into one piece a
             sim segment, each a mesh collider moving with its segment. Its cloth values come from the part's library
             surface: the recipe it is made with (surface-library@people), its row in data/physics/cloth.json, never
             typed here; a part whose recipe has no row is named and left baked. inside/cloth.py runs every part at once
             in Newton's own Python on this machine's card, the loose points first let hang on the body held still at
             its first frame until they rest (REST_MOST, at most HANG_MOST). Written: people_cloth.json (each person and
             part: its points, loose points, material, measures, what was left out and why), layers/people_cloth.usdc
             (each simulated part's baked mesh made invisible and a Mesh in its place, its points every frame:
             /<place>/Characters/<name>/Turned/Cloth/<part>)
    gates    through   no loose point deeper inside the body surface (posed each frame) than the cloth's thickness
                       (bodycloth.MARGIN_MM, the people gates' 3 mm), any frame
             stretch   no edge touching a loose point longer than its built length, or the skin's length for it that
                       frame where the skin draws it longer, by over STRETCH_MOST, past SETTLE
             rests     on a still clip (STILL), the loose points move no faster than the skin would carry them by over
                       REST_MOST on the mean, over the run's last REST_SECONDS

Not here: self contact (a fold may pass through itself), the characters layer's clip cut and start (the layer's
samples are the sim body's own frames from 0), the assembly taking the layer (nothing reads it yet), a crowd (it has
no sim bodies).
"""
import numpy as np


def skinned(points, joints, weights, worlds, bind):
    """The points carried by the skin every frame (frames x points x 3): linear blend of the joints' moves off the
    bind."""
    moves = worlds @ np.linalg.inv(np.asarray(bind, dtype=float))[None]
    homogeneous = np.concatenate([points, np.ones((len(points), 1))], axis=1)
    found = np.zeros((len(worlds), len(points), 3))
    for column in range(joints.shape[1]):
        carried = np.einsum("fpij,pj->fpi", moves[:, joints[:, column]], homogeneous)[..., :3]
        found += carried * weights[None, :, column, None]
    return found / np.maximum(weights.sum(axis=1), 1e-9)[None, :, None]


def material_of(row, points, faces, thickness_m):
    """Newton's cloth values from a cloth.json row and the part's mesh: density, mu, lambda, edge stiffness (the
    bending stiffness over the mean edge length) and the particle radius (half the cloth's thickness)."""
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    mean_edge = float(np.linalg.norm(points[edges[:, 0]] - points[edges[:, 1]], axis=1).mean())
    young, poisson = row["young"], row["poisson"]
    return {"density": row["density"], "mu": row["shear"], "lambda": young * poisson / (1.0 - poisson ** 2),
            "bending": row["bending"] / mean_edge, "radius": thickness_m / 2.0}


def depths(cloth, free, body):
    """Each frame's deepest loose point inside the body surface posed there (metres; 0 when none is inside)."""
    import trimesh
    posed, faces = body
    return np.array([max(0.0, float(trimesh.proximity.signed_distance(
        trimesh.Trimesh(posed[frame], faces, process=False), cloth[frame][free]).max()))
        for frame in range(len(cloth))])


def stretches(cloth, rest, carried, faces, free):
    """Each frame's largest stretch of an edge touching a loose point, less 1: its length over the longer of its
    built length and the length the skin gives it that frame. An edge from a riding point is as long as the bake
    makes it (the walking astronaut's skin draws one 99% past its built length), and the bake's own stretch is the
    people gates'; the cloth's is what it adds."""
    edges = np.unique(np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1), axis=0)
    edges = edges[free[edges].any(axis=1)]
    built = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1)
    riding = np.linalg.norm(carried[:, edges[:, 0]] - carried[:, edges[:, 1]], axis=2)
    now = np.linalg.norm(cloth[:, edges[:, 0]] - cloth[:, edges[:, 1]], axis=2)
    return (now / np.maximum(built[None], riding) - 1.0).max(axis=1)
