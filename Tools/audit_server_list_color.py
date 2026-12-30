#!/usr/bin/env python3
"""LXJ-738: mechanical gate for the server-list selected-row colour.

Proves three things against the original-client screenshot and the fixed source:
  1. Docs/reference/login_flow/01_server_list.png: the selected row band
     (626,283)-(826,308) has exactly one bright colour, (255,219,0), and no
     other bright colour; header and rows 2-4 have only (255,255,255).
  2. The whole dialog panel (596,228)-(847,617) has no (255,234,0) pixel: the
     sibling-version cListDialog constant ServerListDialog.cpp:112 is not the
     CN2025 baseline.
  3. The project side matches the measurement:
     Assets/UI/login_ui/server_list_layout.json dialog.selected_color_srgb ==
     [255,219,0] and Source/LingXuJie/LXJLoginWidget.cpp contains the literal
     FLinearColor::FromSRGBColor(FColor(255, 219, 0, 255)).

Pure stdlib (zlib PNG decode) so it runs on the engine py 3.11 that has no Pillow.
Usage: py Tools/audit_server_list_color.py
Exit 0 = PASS, exit 1 = mismatch.  Blind spot: it proves the screenshot bytes,
not a live render of the implementation (RunPanelCheck covers the Slate colour).
"""
from __future__ import annotations

import json
import struct
import sys
import zlib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PNG = ROOT / "Docs/reference/login_flow/01_server_list.png"
LAYOUT = ROOT / "Assets/UI/login_ui/server_list_layout.json"
CPP = ROOT / "Source/LingXuJie/LXJLoginWidget.cpp"

BANDS = {
    "header": (626, 258, 826, 282),
    "row1": (626, 283, 826, 308),
    "row2": (626, 308, 826, 332),
    "row3": (626, 332, 826, 357),
    "row4": (626, 357, 826, 382),
}
PANEL = (596, 228, 847, 617)


def decode_png(path: Path):
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos = 8
    idat = bytearray()
    width = height = bit_depth = color_type = interlace = None
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
        elif ctype == b"IDAT":
            idat += chunk
        elif ctype == b"IEND":
            break
    if bit_depth != 8 or interlace != 0:
        raise ValueError(f"unsupported PNG depth={bit_depth} interlace={interlace}")
    channels = {2: 3, 6: 4, 0: 1, 4: 2}[color_type]
    raw = zlib.decompress(bytes(idat))
    stride = width * channels
    rows = []
    prev = bytearray(stride)
    p = 0
    for _ in range(height):
        ftype = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ftype == 1:
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                pa = abs(b - c)
                pb = abs(a - c)
                pc = abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        elif ftype != 0:
            raise ValueError(f"bad filter {ftype}")
        rows.append(bytes(line))
        prev = line
    return width, height, channels, rows


def main() -> int:
    width, height, channels, rows = decode_png(PNG)
    issues = []

    def bright_colors(x0, y0, x1, y1):
        c = Counter()
        for y in range(y0, y1):
            line = rows[y]
            for x in range(x0, x1):
                r, g, b = line[x * channels:x * channels + 3]
                if max(r, g, b) >= 140:
                    c[(r, g, b)] += 1
        return c

    for name, band in BANDS.items():
        c = bright_colors(*band)
        expected = {(255, 219, 0)} if name == "row1" else {(255, 255, 255)}
        if set(c) != expected:
            issues.append(f"{name}: bright colours {sorted(c)} != {sorted(expected)}")
        else:
            print(f"{name}: bright only {sorted(expected)} (n={sum(c.values())})")

    panel_yellow = Counter()
    panel_234 = 0
    for y in range(PANEL[1], PANEL[3]):
        line = rows[y]
        for x in range(PANEL[0], PANEL[2]):
            r, g, b = line[x * channels:x * channels + 3]
            if r >= 200 and g >= 120 and b <= 100:
                panel_yellow[(r, g, b)] += 1
            if r == 255 and g == 234 and b == 0:
                panel_234 += 1
    if set(panel_yellow) != {(255, 219, 0)}:
        issues.append(f"panel yellow-ish colours {sorted(panel_yellow)} != [(255,219,0)]")
    if panel_234:
        issues.append(f"panel contains (255,234,0) x{panel_234}: sibling constant leaked into baseline")
    print(f"panel yellow-ish (R>=200,G>=120,B<=100): {sum(panel_yellow.values())} px, colours {sorted(panel_yellow)}; (255,234,0) px={panel_234}")

    layout = json.loads(LAYOUT.read_text(encoding="utf-8"))
    srgb = layout.get("dialog", {}).get("selected_color_srgb")
    if srgb != [255, 219, 0]:
        issues.append(f"layout dialog.selected_color_srgb {srgb} != [255,219,0]")
    else:
        print("layout dialog.selected_color_srgb = [255, 219, 0]")
    lin = layout.get("dialog", {}).get("selected_color")
    want = [1.0, 0.7084, 0.0, 1.0]
    if not isinstance(lin, list) or len(lin) != 4 or any(abs(a - b) > 1e-3 for a, b in zip(lin, want)):
        issues.append(f"layout dialog.selected_color {lin} != {want}")
    else:
        print(f"layout dialog.selected_color = {lin}")

    cpp = CPP.read_text(encoding="utf-8", errors="replace")
    literal = "FLinearColor::FromSRGBColor(FColor(255, 219, 0, 255))"
    if literal not in cpp:
        issues.append("LXJLoginWidget.cpp missing literal: " + literal)
    else:
        print("LXJLoginWidget.cpp contains FromSRGBColor(FColor(255, 219, 0, 255))")

    if issues:
        for issue in issues:
            print("FAIL:", issue)
        print(f"RESULT: FAIL ({len(issues)} issue(s))")
        return 1
    print("RESULT: PASS (screenshot row1 (255,219,0) x362-equivalent, no 255,234,0, layout+source match)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
