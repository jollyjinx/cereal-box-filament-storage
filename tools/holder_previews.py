"""Render assembled models in Blender, or generate slicer plate previews."""

from io import BytesIO
from xml.etree import ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw


def plate_views(parts, root):
    # Rasterize the actual build transforms. The red channel in pick_1 is the
    # identify_id from model_settings.config, not the mesh or object number.
    ids = {1: 139, 3: 150, 5: 213}
    images = {
        key: Image.new("RGBA", (512, 512))
        for key in ("top", "pick", "plate", "plate_no_light")
    }
    draw = {k: ImageDraw.Draw(im) for k, im in images.items()}
    for item in ET.fromstring(root).findall(".//{*}item"):
        i = int(item.get("objectid")) - 1
        t = np.fromstring(item.get("transform"), sep=" ").reshape(4, 3)
        m = parts[i]
        v = m.vertices @ t[:3] + t[3]
        n = m.face_normals @ t[:3]
        for iso in (False, True):
            if iso:
                # Downward view from the front right.
                basis = np.array(
                    [
                        [0.707107, 0.707107, 0],
                        [0.5, -0.5, -0.707107],
                        [0.5, -0.5, 0.707107],
                    ]
                )
                points = (v - [128, 128, 0]) @ basis.T * 2 + [256, 256, 0]
            else:
                basis = np.diag([1, -1, 1])
                points = v * [2, -2, 1] + [0, 512, 0]
            faces = m.faces
            normals = n @ basis.T
            order = np.argsort(points[faces, 2].mean(axis=1))
            for j in order[normals[order, 2] > 1e-6]:
                polygon = list(map(tuple, points[faces[j], :2]))
                gray = int(np.clip(115 + normals[j] @ [-40, -48, 113], 70, 250))
                draw["plate" if iso else "top"].polygon(
                    polygon, (gray, gray, gray, 255)
                )
                if iso:
                    draw["plate_no_light"].polygon(polygon, (255, 255, 255, 254))
                else:
                    draw["pick"].polygon(polygon, (ids[i], 0, 0, 255))
    files = {}
    for key, im in images.items():
        buf = BytesIO()
        im.save(buf, format="PNG")
        files[f"Metadata/{key}_1.png"] = buf.getvalue()
    return files
