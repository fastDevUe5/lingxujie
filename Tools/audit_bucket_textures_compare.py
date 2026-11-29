"""Compare every bucket texture with the P1-era one: step 2 of Tools/audit_textures.sh.

Needs Pillow, which the engine python does not have - Tools/env.sh exports LXJ_IMG_PY for this.

Classification per bucket:
  identical - mean absolute channel difference below 1.5 (encoding noise)
  flipped   - closer to the vertically flipped P1 texture than to the original (the grass bug)
  different - neither; needs a look

Exit code = number of buckets that are flipped or different.
"""

import json
import os
import sys

from PIL import Image

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "Saved", "scratch", "bucket_textures")
INDEX = os.path.join(OUT_DIR, "index.json")
TOLERANCE = 1.5


def load(path):
    return Image.open(path).convert("RGB")


def pixels(image):
    return list(image.get_flattened_data()) if hasattr(image, "get_flattened_data") else list(image.getdata())


def flip_vertical(image):
    width, height = image.size
    data = pixels(image)
    rows = [data[row * width:(row + 1) * width] for row in range(height)]
    return [value for row in reversed(rows) for value in row]


def mae(a, b):
    total = 0
    for left, right in zip(a, b):
        total += abs(left[0] - right[0]) + abs(left[1] - right[1]) + abs(left[2] - right[2])
    return total / (len(a) * 3.0)


def main():
    if not os.path.exists(INDEX):
        print("no index at %s - run: bash Tools/audit_textures.sh" % INDEX)
        return 2
    with open(INDEX, encoding="utf-8") as handle:
        rows = json.load(handle)

    counts = {"identical": 0, "flipped": 0, "different": 0, "skipped": 0}
    problems = []

    for row in rows:
        now_file, p1_file = row.get("now_file"), row.get("p1_file")
        if not (now_file and p1_file and os.path.exists(now_file) and os.path.exists(p1_file)):
            counts["skipped"] += 1
            continue
        now, p1 = load(now_file), load(p1_file)
        if now.size != p1.size:
            counts["different"] += 1
            problems.append("%s: size %s vs %s" % (row["label"], now.size, p1.size))
            continue
        a, b = pixels(now), pixels(p1)
        straight = mae(a, b)
        flipped = mae(a, flip_vertical(p1))
        if straight < TOLERANCE:
            counts["identical"] += 1
        elif flipped < TOLERANCE and flipped < straight:
            counts["flipped"] += 1
            problems.append("%s (%s): FLIPPED, mae %.1f flipped vs %.1f straight"
                            % (row["label"], row["slug"], flipped, straight))
        else:
            counts["different"] += 1
            problems.append("%s (%s): differs, mae %.1f (flipped %.1f)"
                            % (row["label"], row["slug"], straight, flipped))

    print("== bucket texture audit ==")
    for key in ("identical", "flipped", "different", "skipped"):
        print("  %-10s %d" % (key, counts[key]))
    if problems:
        print()
        print("needs attention:")
        for line in problems:
            print("  " + line)
    else:
        print()
        print("every compared bucket matches its P1 texture exactly")

    uncomparable = [row["label"] for row in rows if row.get("p1_error")]
    if uncomparable:
        print()
        print("no Props/Textures counterpart (cannot compare, not a failure): %s"
              % ", ".join(uncomparable))

    return counts["flipped"] + counts["different"]


if __name__ == "__main__":
    sys.exit(main())
