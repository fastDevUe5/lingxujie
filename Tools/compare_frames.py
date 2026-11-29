"""Compare Saved/frames/current against Saved/frames/baseline, one file per viewpoint.

Needs Pillow, which is why Tools/env.sh exports LXJ_IMG_PY. Part of Tools/audit_frames.sh.

Per frame:
  mean  - mean of the largest channel difference over the whole frame
  bad%  - share of pixels whose largest channel difference exceeds BAD_PIXEL

A frame fails when mean > MAX_MEAN or bad% > MAX_BAD_PERCENT. The limits are calibrated from measurement
on this level: two consecutive captures of an unchanged scene differ by mean 6-9 and bad 2-6% because the
flames, smoke and cloth move and TAA/Lumen recompute. A real break is far above that (a missing wall or a
black material moves tens of percent of the frame), so 20 / 20 leaves the noise safely below and a
regression far above.

Exit code = number of frames that failed.
"""

import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASELINE = os.path.join(ROOT, "Saved", "frames", "baseline")
CURRENT = os.path.join(ROOT, "Saved", "frames", "current")

# Calibrated by measurement, twice: once with the editor's default rendering and once with the noisy
# features off (Epic's Screenshot Comparison Tool does the same thing with "Disable Noisy Rendering
# Features"). Quiet rendering is what Tools/audit_frames.sh now uses, and it halved the noise:
#   quiet, two consecutive captures of an unchanged scene: worst frame mean 7.2, bad 5.4%
#   quiet, one wall bucket raised by 400 cm:               worst frame mean 16.0, bad 9.6%
#   default rendering, same measurements:                  8.7 / 4.4%   and   17.6 / 10.6%
# 10.5 / 7.5 sits in the gap with a margin on both sides. The earlier pair (20/20) let a real break
# through; guessing thresholds instead of measuring them is what produced that.
MAX_MEAN = 10.5
MAX_BAD_PERCENT = 7.5
BAD_PIXEL = 40


def pixels(image):
    return list(image.get_flattened_data()) if hasattr(image, "get_flattened_data") else list(image.getdata())


def compare(baseline_path, current_path):
    baseline = Image.open(baseline_path).convert("RGB")
    current = Image.open(current_path).convert("RGB")
    if baseline.size != current.size:
        return None, "size %s vs %s" % (baseline.size, current.size)
    a, b = pixels(baseline), pixels(current)
    total = 0
    bad = 0
    for left, right in zip(a, b):
        worst = max(abs(left[0] - right[0]), abs(left[1] - right[1]), abs(left[2] - right[2]))
        total += worst
        if worst > BAD_PIXEL:
            bad += 1
    count = len(a)
    return (total / float(count), 100.0 * bad / count), None


def main():
    if not os.path.isdir(BASELINE):
        print("no baseline at %s - run: bash Tools/audit_frames.sh --baseline" % BASELINE)
        return 2
    if not os.path.isdir(CURRENT):
        print("no current capture at %s - run: bash Tools/audit_frames.sh" % CURRENT)
        return 2

    names = sorted(name for name in os.listdir(BASELINE) if name.endswith(".png"))
    if not names:
        print("baseline folder is empty")
        return 2

    failed = []
    missing = []
    worst = []
    for name in names:
        current_path = os.path.join(CURRENT, name)
        if not os.path.exists(current_path):
            missing.append(name)
            continue
        numbers, problem = compare(os.path.join(BASELINE, name), current_path)
        if problem:
            failed.append((name, problem))
            continue
        mean, bad_percent = numbers
        worst.append((mean, bad_percent, name))
        if mean > MAX_MEAN or bad_percent > MAX_BAD_PERCENT:
            failed.append((name, "mean %.1f (limit %.0f), bad pixels %.1f%% (limit %.0f%%)"
                           % (mean, MAX_MEAN, bad_percent, MAX_BAD_PERCENT)))

    worst.sort(reverse=True)
    print("== city viewpoints ==")
    print("  compared %d, missing %d, failed %d"
          % (len(names) - len(missing), len(missing), len(failed)))
    if worst:
        print("  worst five (mean, bad%):")
        for mean, bad_percent, name in worst[:5]:
            print("    %-26s %6.2f  %5.1f%%" % (name, mean, bad_percent))
    if missing:
        print("  missing frames: %s" % ", ".join(missing[:8]))
    if failed:
        print()
        print("  FAILED:")
        for name, reason in failed:
            print("    %-26s %s" % (name, reason))
        print()
        print("  Compare %s against %s before changing anything else." % (CURRENT, BASELINE))
    else:
        print()
        print("  every viewpoint matches the baseline within the limits")

    return len(failed) + len(missing)


if __name__ == "__main__":
    sys.exit(main())
