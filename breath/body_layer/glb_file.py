"""Copied from SCORE's `tools/props/glb_file.py` at 6e292caf7 (#254): only what BREATH reaches (accessor_array, read,
write). SCORE keeps the original; a fix is made there and copied here.

Its docstring there:

Edit a finished model file in place: stand it upright, pad its texture maps, shrink them, and cut triangles out.

All three work on the file's own bytes rather than through a 3D package, because a round trip through
trimesh or Blender drops maps or smooth normals from these files. numpy, scipy, trimesh and Pillow only.

A Pixal3D model comes out in the tilted camera of the picture it was built from. `upright_turn`
finds the turn that stands it up; `turned` applies it to the positions and normals.

The bake leaves black between the UV pieces and almost no margin. As the game draws the model
further away it reads smaller copies of each picture, and that black bleeds into the pieces'
edges; thin parts are nearly all edge and go patchy. `padded` gives every texel outside the pieces
the colour of the nearest texel inside one, in every map.
"""
import json
import struct
import numpy as np


FLOAT = 5126
INDEX_KINDS = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32}


def read(path):
    """The file as (document, list of each buffer view's bytes)."""
    data = open(path, "rb").read()
    length = struct.unpack("<I", data[12:16])[0]
    document = json.loads(data[20:20 + length])
    rest = data[20 + length:]
    binary = rest[8:8 + struct.unpack("<I", rest[:4])[0]]
    views = [binary[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]]
             for view in document["bufferViews"]]
    return document, views


def write(document, views, path):
    """Rebuild the one binary buffer from `views`, each aligned to four bytes, and write the file."""
    chunks, offset = [], 0
    for view, blob in zip(document["bufferViews"], views):
        view["byteOffset"], view["byteLength"], view["buffer"] = offset, len(blob), 0
        chunks.append(blob + b"\0" * (-len(blob) % 4))
        offset += len(chunks[-1])
    binary = b"".join(chunks)
    document["buffers"] = [{"byteLength": len(binary)}]
    text = json.dumps(document, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(path, "wb") as out:
        out.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(text) + 8 + len(binary)))
        out.write(struct.pack("<I", len(text)) + b"JSON" + text)
        out.write(struct.pack("<I", len(binary)) + b"BIN\0" + binary)


def accessor_array(document, views, index):
    """An accessor's values as a numpy array, one row per element."""
    accessor = document["accessors"][index]
    width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[accessor["type"]]
    kind = np.float32 if accessor["componentType"] == FLOAT else INDEX_KINDS[accessor["componentType"]]
    view = document["bufferViews"][accessor["bufferView"]]
    if view.get("byteStride"):
        raise ValueError("interleaved buffer views are not handled")
    values = np.frombuffer(views[accessor["bufferView"]], dtype=kind, count=accessor["count"] * width,
                           offset=accessor.get("byteOffset", 0))
    return values.reshape(-1, width) if width > 1 else values
