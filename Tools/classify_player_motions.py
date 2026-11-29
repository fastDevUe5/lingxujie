"""Classify the player's 466 opaque motions (m001..m466) into idle / walk / run / attack by measurement.

The client's man.chx lists them by number only - there is no name saying "walk". Guessing from filenames is
impossible, and rendering all 466 to look would cost hours. But the skeleton data answers it directly:

  * a locomotion cycle swings the two thighs in antiphase, and its first frame matches its last
  * an idle barely moves at all
  * a run is a walk with bigger, faster leg swing
  * an attack is dominated by the arms and is not cyclic

So for each clip this measures: duration, how far the thighs and the arms travel, the antiphase score
between L/R thigh, and how close the last frame is to the first (loopability). The result is a CSV plus a
ranked shortlist, which is what the importer should be pointed at.

    py Tools/classify_player_motions.py [--limit N]
"""

import math
import os
import struct
import sys

STUDY = r"C:\Users\tk\Desktop\moxiang-study"
ANM_FOLDER = os.path.join(STUDY, "resources", "anm")
OUT_CSV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "Saved", "scratch", "player_motions.csv")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_mod_anim_gltf as exporter  # noqa: E402 - reuse the proven parser

TICK_RATE = 30.0
THIGH_HINTS = ("L Thigh", "R Thigh", "L Calf", "R Calf")
ARM_HINTS = ("L UpperArm", "R UpperArm", "L Forearm", "R Forearm", "L Hand", "R Hand")


def quat_angle(a, b):
    """Angle in degrees between two quaternions."""
    dot = abs(sum(x * y for x, y in zip(a, b)))
    dot = max(-1.0, min(1.0, dot))
    return math.degrees(2.0 * math.acos(dot))


def track_amplitude(track):
    """Largest angle between any two rotation keys, in degrees."""
    rotations = [value for _ticks, value in track["rotations"]]
    if len(rotations) < 2:
        return 0.0
    base = rotations[0]
    return max(quat_angle(base, other) for other in rotations)


def series(track):
    return [value for _ticks, value in track["rotations"]]


def antiphase(a, b):
    """How consistently two bones are out of phase, in [-1, 1]; +1 means perfectly opposite."""
    if not a or not b or len(a) < 4 or len(b) < 4:
        return 0.0
    count = min(len(a), len(b))
    dots = []
    for index in range(count):
        dot = sum(x * y for x, y in zip(a[index], b[index]))
        dots.append(dot)
    mean = sum(dots) / len(dots)
    if mean > -0.2:
        return 0.0
    return -mean


def loop_error(track):
    rotations = series(track)
    if len(rotations) < 2:
        return 180.0
    return quat_angle(rotations[0], rotations[-1])


def classify(path):
    tracks = exporter.parse_anm(path)
    if not tracks:
        return None

    duration = 0.0
    for track in tracks.values():
        for group in ("positions", "rotations", "scales"):
            if track[group]:
                duration = max(duration, track[group][-1][0] / TICK_RATE)

    thigh = [name for name in tracks if any(hint in name for hint in THIGH_HINTS[:2])]
    arm = [name for name in tracks if any(hint in name for hint in ARM_HINTS)]

    thigh_amp = max([track_amplitude(tracks[name]) for name in thigh], default=0.0)
    arm_amp = max([track_amplitude(tracks[name]) for name in arm], default=0.0)

    left = next((name for name in thigh if "L Thigh" in name), None)
    right = next((name for name in thigh if "R Thigh" in name), None)
    phase = antiphase(series(tracks[left]), series(tracks[right])) if left and right else 0.0

    loop = max([loop_error(tracks[name]) for name in thigh], default=180.0)

    return {
        "file": os.path.basename(path),
        "seconds": round(duration, 2),
        "bones": len(tracks),
        "thigh_amp": round(thigh_amp, 1),
        "arm_amp": round(arm_amp, 1),
        "antiphase": round(phase, 2),
        "loop_error": round(loop, 1),
    }


def guess(row):
    """A coarse label from the measurements; the shortlist is what matters, not the label."""
    if row["thigh_amp"] < 8 and row["arm_amp"] < 8:
        return "idle-ish"
    if row["antiphase"] >= 0.25 and row["loop_error"] <= 25:
        return "walk/run"
    if row["arm_amp"] > row["thigh_amp"] * 1.5:
        return "attack-ish"
    return "other"


def main(argv):
    limit = None
    if "--limit" in argv:
        limit = int(argv[argv.index("--limit") + 1])

    names = sorted(name for name in os.listdir(ANM_FOLDER)
                   if name.lower().startswith("m") and name.lower().endswith(".anm")
                   and name.lower()[1:4].isdigit())
    if limit:
        names = names[:limit]
    print("clips: %d" % len(names))

    rows = []
    for index, name in enumerate(names, 1):
        row = classify(os.path.join(ANM_FOLDER, name))
        if row is None:
            continue
        row["guess"] = guess(row)
        rows.append(row)
        if index % 50 == 0:
            print("  ... %d/%d" % (index, len(names)))

    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    columns = ["file", "seconds", "bones", "thigh_amp", "arm_amp", "antiphase", "loop_error", "guess"]
    with open(OUT_CSV, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(",".join(columns) + "\n")
        for row in rows:
            handle.write(",".join(str(row[column]) for column in columns) + "\n")
    print("wrote %s (%d rows)" % (OUT_CSV, len(rows)))

    counts = {}
    for row in rows:
        counts[row["guess"]] = counts.get(row["guess"], 0) + 1
    print("guesses:", ", ".join("%s=%d" % pair for pair in sorted(counts.items())))

    print()
    print("== best walk/run candidates (antiphase, loop, thigh swing) ==")
    walk = sorted((row for row in rows if row["guess"] == "walk/run"),
                  key=lambda row: (-row["antiphase"], row["loop_error"]))
    for row in walk[:10]:
        print("  %-10s %5.2fs thigh %5.1f arm %5.1f phase %.2f loop %5.1f"
              % (row["file"], row["seconds"], row["thigh_amp"], row["arm_amp"],
                 row["antiphase"], row["loop_error"]))

    print()
    print("== calmest clips (idle candidates) ==")
    idle = sorted(rows, key=lambda row: row["thigh_amp"] + row["arm_amp"])
    for row in idle[:6]:
        print("  %-10s %5.2fs thigh %5.1f arm %5.1f"
              % (row["file"], row["seconds"], row["thigh_amp"], row["arm_amp"]))

    print()
    print("== most arm-dominant (attack candidates) ==")
    attack = sorted((row for row in rows if row["seconds"] > 0.6),
                    key=lambda row: -(row["arm_amp"] - row["thigh_amp"]))
    for row in attack[:6]:
        print("  %-10s %5.2fs thigh %5.1f arm %5.1f phase %.2f"
              % (row["file"], row["seconds"], row["thigh_amp"], row["arm_amp"], row["antiphase"]))


if __name__ == "__main__":
    main(sys.argv[1:])
