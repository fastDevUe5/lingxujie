"""Render .mod silhouettes into one contact sheet - judge shape before colour.

The character work repeatedly started from texture colour and only later discovered that the
model was the wrong garment (23250 is trousers, 23000 is a knee-length robe, m_body04 is the
full-length Taoist robe). This tool parses the mesh directly and projects every triangle on X/Y, so
the shape can be compared with the reference first.

    python Tools/render_silhouettes.py --out Saved/silhouettes.png m_body04 23000 23170
    python Tools/render_silhouettes.py --range 23000 23290 --out Saved/cloth.png

Pillow is required. It is available in the DSH bundled Python, not in the engine's `py`; run it with
that interpreter (or any Python that has Pillow). The .mod parser itself is pure stdlib.
"""

import argparse
import os
import sys

from PIL import Image, ImageDraw

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import export_mod_anim_gltf as mod  # noqa: E402

MOD_DIR = r"C:\Users\tk\Desktop\moxiang-study\resources\mod"


def render_one(path, cell_w, cell_h, label, draw, index):
    objects = mod.parse_mod(path)
    mesh = next((obj for obj in objects if "triangles" in obj and obj.get("positions")), None)
    if mesh is None:
        return False
    positions = mesh["positions"]
    xs = [p[0] for p in positions]
    ys = [p[1] for p in positions]
    min_x, max_x, min_y, max_y = min(xs), max(xs), min(ys), max(ys)
    span_x, span_y = max(max_x - min_x, 1.0), max(max_y - min_y, 1.0)
    scale = min((cell_w - 30) / span_x, (cell_h - 50) / span_y)
    ox = index * cell_w + cell_w / 2
    oy = cell_h - 30

    def project(point):
        return (ox + (point[0] - (min_x + max_x) / 2) * scale,
                oy - (point[1] - min_y) * scale)

    for tri_index, triangle in enumerate(mesh["triangles"]):
        try:
            points = [project(positions[i]) for i in triangle]
        except IndexError:
            continue
        shade = 90 + (tri_index * 37) % 120
        draw.polygon(points, fill=(shade, shade, shade), outline=(30, 30, 30))
    draw.text((index * cell_w + 6, cell_h - 24), label, fill=(235, 235, 235))
    return True


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", help="model stems, e.g. m_body04 23000")
    parser.add_argument("--range", nargs=2, help="inclusive start/end stems by step 10")
    parser.add_argument("--out", required=True)
    parser.add_argument("--mod-dir", default=MOD_DIR)
    args = parser.parse_args(argv[1:])

    names = list(args.names)
    if args.range:
        start, end = int(args.range[0]), int(args.range[1])
        names.extend(str(value) for value in range(start, end + 1, 10))
    if not names:
        parser.error("give at least one model name or --range")

    cell_w, cell_h = 220, 380
    sheet = Image.new("RGB", (len(names) * cell_w, cell_h), (18, 18, 18))
    draw = ImageDraw.Draw(sheet)
    for index, name in enumerate(names):
        path = os.path.join(args.mod_dir, name + ".mod")
        if not os.path.exists(path):
            draw.text((index * cell_w + 6, cell_h - 24), name + " MISSING", fill=(255, 80, 80))
            continue
        render_one(path, cell_w, cell_h, name, draw, index)
    directory = os.path.dirname(args.out)
    if directory:
        os.makedirs(directory, exist_ok=True)
    sheet.save(args.out)
    print("wrote %s (%d models)" % (args.out, len(names)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
