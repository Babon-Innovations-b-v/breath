"""Copied from SCORE's `tools/characters/skel_usd.py` at 6e292caf7 (#254): only what BREATH reaches (_COMPONENTS,
accessor, read_glb). SCORE keeps the original; a fix is made there and copied here.

Its docstring there:

Turn one built character (a skinned, animated glTF binary from tools/characters/people/) into an OpenUSD asset with
UsdSkel: the framework's canonical form of a character, which every place's stage references as often as it is cast.

    .venv/bin/python tools/characters/skel_usd.py <character.glb> --out <folder> [--seconds 12]

The asset `<out>/<character>.usdc`, its maps in `<out>/textures/`:

    /Character                 SkelRoot, the asset's default prim; the cast's transform goes on it
      Turned                   the file's own turn (the body model builds people facing +z; a laid character faces -z)
        Skeleton               the file's joints, bind and rest transforms; `skel:animationSource` picks the clip
        Body/<node>/<part>     one skinned mesh per primitive of each mesh node of the file (`far`, `person`,
                               `work_navy`, `head_f2`, ...), every one bound to the Skeleton; the cast shows the
                               nodes a character wears and hides the rest
        Body/<node>/<part>/<shape>  a part's morph targets (the prop route's settled garments, garment_bake.py) as
                               UsdSkel blend shapes, only the points each moves, named as the mesh's
                               `extras.targetNames` (`<clip>.<number>`)
      Animations/<clip>        one SkelAnimation per clip of the file, at the file's 30 frames a second, with the
                               weights of the blend shapes it keys (its own, `<clip>.*`, else the shared
                               correctives every clip keys), as the glTF plays them
      Looks/<material>         UsdPreviewSurface per material of the file: its picture, or its flat colour

A clip that runs round is repeated to fill `--seconds`, so a character the cast starts part-way into its clip (a
time offset on its reference) still moves for the whole of a review's walk; a clip that plays once (clips.ONCE in
the people tools: lifting, the car door) is written once and holds its last frame.

Nothing is guessed: the joints, weights (four a vertex, as the file has them), bind matrices and keys are the file's
own, read with numpy and written with usd-core (Pixar's OpenUSD, Apache 2.0 with a trademark clause).
"""
import json
import pathlib
import struct
import numpy as np


_COMPONENTS = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read_glb(path):
    """The file as (document, its binary chunk)."""
    data = pathlib.Path(path).read_bytes()
    length = struct.unpack("<I", data[12:16])[0]
    document = json.loads(data[20:20 + length])
    rest = data[20 + length:]
    return document, rest[8:8 + struct.unpack("<I", rest[:4])[0]]


def accessor(document, blob, index):
    """One accessor's values as an array of (count, width), or (count,) for scalars."""
    found = document["accessors"][index]
    view = document["bufferViews"][found["bufferView"]]
    kind = np.dtype(_COMPONENTS[found["componentType"]])
    width = _WIDTH[found["type"]]
    start = view.get("byteOffset", 0) + found.get("byteOffset", 0)
    stride = view.get("byteStride", kind.itemsize * width)
    if stride != kind.itemsize * width:
        raise ValueError(f"accessor {index}: interleaved data is not read here")
    values = np.frombuffer(blob, kind, found["count"] * width, start)
    return values.reshape(found["count"], width) if width > 1 else values
