"""Fold every validated object class into the skill doc's class register.

Convention: any NEXT-SESSION section whose heading carries `[CLASS:名称]` documents a class that has
been brought into the scene and validated (usually after several rounds with the owner). This script
collects those sections, extracts the essentials, and rewrites the class register inside
Docs/SKILL-MAP-RECON.md between the two marker comments. Running it twice is safe.

    python Tools/harvest_skill.py            # rewrite the register
    python Tools/harvest_skill.py --check    # exit 1 if the register is out of date
"""

import glob
import os
import re
import sys

PROJECT = r"C:/Users/tk/Desktop/lingxujie"
DOCS = os.path.join(PROJECT, "Docs")
SKILL = os.path.join(DOCS, "SKILL-MAP-RECON.md")
BEGIN = "<!-- CLASS-REGISTER:BEGIN -->"
END = "<!-- CLASS-REGISTER:END -->"
HEADING = re.compile(r"^##\s+(?P<number>[0-9]+)\.\s*(?P<title>.*?)\[CLASS:(?P<name>[^\]]+)\]", re.M)


def sections():
    """Yield (number, title, body, source file) for every class-tagged section."""
    paths = [os.path.join(DOCS, "NEXT-SESSION.md")]
    paths += sorted(glob.glob(os.path.join(DOCS, "sessions", "*.md")))
    for path in paths:
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8").read()
        matches = list(HEADING.finditer(text))
        for index, match in enumerate(matches):
            start = match.end()
            stop = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            body = text[start:stop]
            yield (match.group("number"), match.group("name").strip(),
                   match.group("title").strip(), body, os.path.basename(path))


def first_line(body, keywords):
    """Prefer an explicit conclusion line; fall back to any line mentioning the keywords."""
    best = ""

    for line in body.splitlines():
        text = line.strip().lstrip("-*0123456789. ")
        if not text or text.startswith("#"):
            continue
        lowered = text.lower()
        if any(text.startswith(keyword) for keyword in ("结论", "判据", "规则")):
            return text[:160]
        if not best and any(keyword in lowered for keyword in keywords):
            best = text[:160]
    return best


def build_register():
    rows = ["| 类 | 结论（自动汇总） | 来源 |", "| --- | --- | --- |"]
    seen = set()
    for number, name, title, body, source in sections():
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        verdict = first_line(body, ("结论", "判据", "规则", "verdict"))
        rows.append("| %s | %s | %s 第 %s 节 |" % (name, verdict or "(待补一句话结论)", source, number))
    if len(rows) == 2:
        rows.append("| （还没有登记任何类） | 用 `[CLASS:名称]` 标记 NEXT-SESSION 的小节即可自动收进来 | — |")
    return "\n".join(rows)


def main():
    text = open(SKILL, encoding="utf-8").read()
    if BEGIN not in text or END not in text:
        print("skill doc is missing the %s / %s markers" % (BEGIN, END))
        return 1
    head, rest = text.split(BEGIN, 1)
    _, tail = rest.split(END, 1)
    register = build_register()
    updated = head + BEGIN + "\n" + register + "\n" + END + tail

    check = "--check" in sys.argv
    if check:
        if updated != text:
            print("class register OUT OF DATE - run: python Tools/harvest_skill.py")
            return 1
        print("class register is up to date")
        return 0

    if updated == text:
        print("class register already up to date")
        return 0
    open(SKILL, "w", encoding="utf-8", newline="").write(updated)
    print("class register updated (%d rows)" % register.count("\n|"))
    return 0


sys.exit(main())
