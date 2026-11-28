"""Rewrite the height texture with its rows flipped.

World Y in Unreal is -client z, while the PNG rows run along +z, so the material was sampling the
mirrored row and the conform mask used the height of the wrong place. Flipping the rows here fixes
it without touching the material graph.
"""

import struct

from PIL import Image

HFL = r"C:/Users/tk/Desktop/moxiang-study/resources/hfl/17.hfl"
OUT = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/heightfield17.png"
GRID = 513
HEADER = 112

raw = open(HFL, "rb").read()
values = struct.unpack_from("<%df" % (GRID * GRID), raw, HEADER)
low, high = min(values), max(values)

image = Image.new("I;16", (GRID, GRID))
pixels = [0] * (GRID * GRID)
span = high - low
for row in range(GRID):
    source = row * GRID
    target = (GRID - 1 - row) * GRID
    for col in range(GRID):
        pixels[target + col] = int((values[source + col] - low) / span * 65535)
image.putdata(pixels)
image.save(OUT)
print("heightfield rewritten, rows flipped, range %.0f..%.0f cm" % (low, high))
