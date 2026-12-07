"""Copied from SCORE's `score/stages/sim_body/inside/landmarks/_table.py` at 6e292caf7 (#254): only what BREATH reaches
(LANDMARKS: the eight head marks `generated.soma_marks` reads). SCORE keeps the original; a fix is made there and copied here.

Its docstring there:

SCORE's landmark set (#70; CONTEXT.md "landmark set"), generated from the landmark study of 2026-10-29 (its
scripts kept with the study, outside the repository); its links and trusts are level 1's to write (`tuning.rewritten`). Each row: the SOMA mesh face and its barycentric weights (every person's mesh
shares the template's topology), the SOMA segment, the MyoFullBody body and the bone point on it (body-local
metres, source model: a sized body scales it), the link (where the skin's landmark stands off the bone point, in
the body's frame, metres, not scaled), the trust (0 to 1: the solver's weight) and whether the solver takes it.
Read `__init__.py` for how they were found.
"""



# name: (face, barycentric, SOMA segment, body, bone point, link, trust, solver)
LANDMARKS = {
    "head_side_l": (1034, (0.30273, 0.08985, 0.60742), "Head", "head",
        (-0.01133, 0.09595, -0.06973), (-0.005166, 0.004005, -0.001883), 0.2232, True),
    "head_side_r": (5537, (0.30183, 0.61371, 0.08446), "Head", "head",
        (-0.01133, 0.09595, 0.06973), (-0.005166, 0.004005, 0.001883), 0.2232, True),
    "jugular_notch": (1099, (0.02029, 0.73238, 0.24733), "Chest", "torso",
        (0.02798, 0.36499, -2e-05), (0.0299499, -2.09205e-05, 1.99315e-05), 0.6177, True),
    "head_vertex": (578, (0, 1, 0), "Head", "head",
        (-0.00767, 0.15057, 0), (-0.000694, 0.007087, 5e-06), 0.1924, True),
    "forehead": (165, (0.00754, 0.74252, 0.24994), "Head", "head",
        (0.08109, 0.08766, 0), (0.012166, 0.008719, 1.1e-05), 0.2232, True),
    "opisthocranion": (1026, (0.20286, 0.55799, 0.23915), "Head", "head",
        (-0.08124, 0.05857, -0.0078), (-0.001595, -0.001186, -0.000407), 0.2231, True),
    "nasion": (13, (0, 1, 0), "Head", "head",
        (0.0795, 0.0648, 0), (0.013802, -0.009186, 0.000125), 0.2232, True),
    "menton": (274, (0, 1, 0), "Head", "head",
        (0.068, -0.0427, 0), (-6e-06, -0.01396, 0.00014), 0.2232, True),
}
