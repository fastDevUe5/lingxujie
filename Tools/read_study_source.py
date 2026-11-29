"""Copy a legacy-codepage file from the study area into Saved/scratch as UTF-8, so it can be read.

The TW client source under moxiang-study/client_src is CP949 (Korean comments); the CN data tables are
GB18030. Editors and the read tool assume UTF-8, so reading those files in place gives mojibake.

The study area is read-only for this project (one-way: study -> project), so the converted copy goes to
Saved/scratch/research/ and nothing is written back.

    py Tools/read_study_source.py "C:/Users/tk/Desktop/moxiang-study/client_src/tw/[Client]MH/CharMake.cpp"
    py Tools/read_study_source.py --print ".../CharMake.h"      # also dump the text

Prints the chosen encoding and the output path; exits 1 if a file is missing.
"""

import os
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(PROJECT, "Saved", "scratch", "research")
CANDIDATES = ("cp949", "gb18030", "utf-8")


def convert(path):
    if not os.path.exists(path):
        print("missing: %s" % path)
        return None
    raw = open(path, "rb").read()
    best = None
    for index, encoding in enumerate(CANDIDATES):
        text = raw.decode(encoding, errors="replace")
        score = (text.count("\ufffd"), index)
        if best is None or score < best[0]:
            best = (score, encoding, text)
    (_, encoding, text) = best
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, os.path.basename(path))
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    print("%-32s %7d bytes  %-8s -> %s" % (os.path.basename(path), len(raw), encoding, out))
    return text


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    show = "--print" in argv
    paths = [arg for arg in argv if arg != "--print"]
    for path in paths:
        text = convert(path)
        if text is None:
            return 1
        if show:
            print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
