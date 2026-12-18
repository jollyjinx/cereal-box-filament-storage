"""Shared 3MF and solid mesh operations."""

from pathlib import Path
import re
from xml.etree import ElementTree as ET

import manifold3d as md
import numpy as np
import trimesh as tm

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"


def model(i):
    return f"3D/Objects/object_{i}.model"


def read(z, i):
    root = ET.fromstring(z.read(model(i)))
    v = [[float(e.get(j)) for j in "xyz"] for e in root.findall(".//{*}vertex")]
    f = [[int(e.get("v" + j)) for j in "123"] for e in root.findall(".//{*}triangle")]
    return tm.Trimesh(v, f, process=False)


def solid(m):
    return md.Manifold(
        md.Mesh64(np.array(m.vertices), np.array(m.faces, dtype=np.uint64))
    )


def mesh(a):
    assert a.status() == md.Error.NoError and len(a.decompose()) == 1
    m = a.to_mesh64()
    return tm.Trimesh(m.vert_properties, m.tri_verts, process=False)


def replace_mesh(data, m):
    v = "".join(
        '     <vertex x="%.10g" y="%.10g" z="%.10g"/>\n' % tuple(row)
        for row in m.vertices
    )
    f = "".join(
        '     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(row) for row in m.faces
    )
    xml = f"<mesh>\n    <vertices>\n{v}    </vertices>\n    <triangles>\n{f}    </triangles>\n   </mesh>"
    return re.sub(b"<mesh>.*?</mesh>", xml.encode(), data, flags=re.S)
