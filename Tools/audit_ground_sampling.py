#!/usr/bin/env python
"""Pure-math regression audit for the 103 ground UV consumer (no engine/assets).

Proves that the current local-cell material recipe in
Tools/replica_map_materials.py::make_ground_material is identical to the original
SS3DRendererForMuk.dll SetHFieldTexMatrix4 + D3DTADDRESS_MIRROR path:

    original:  u = x/tile - parity_x - rect.x/tile, then tri(u') via MIRROR
    current:   frac(x/tile), then swap/flip by tile direction

The parity subtraction and +1 direction offsets cancel under the triangle wave
when rect starts on an even 400 cm boundary.  The 103 HFL header rect is checked
here; all 65536 cells have direction 0.  This audit deliberately does not read
or write any engine asset, and it never launches the client.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
from replica_map_convert import parse_hfl  # noqa: E402

HFL = Path(r"C:\Users\tk\Desktop\moxiang-study\extracted\Map\103.hfl")
LEDGER = ROOT / "Saved/CharMakeGround/ledger.json"
TILE = 200.0


def tri(t: float) -> float:
    return 1.0 - abs(1.0 - ((t % 2.0)))


def original(x: float, z: float, direction: int, rect_x: float, rect_z: float):
    ix, iz = math.floor(x / TILE), math.floor(z / TILE)
    u = x / TILE - (ix & 1) - rect_x / TILE
    v = z / TILE - (iz & 1) - rect_z / TILE
    if direction == 0:
        u2, v2 = u, v
    elif direction == 1:
        u2, v2 = v, u + 1.0
    elif direction == 2:
        u2, v2 = u + 1.0, v + 1.0
    else:
        u2, v2 = v + 1.0, u
    return tri(u2), tri(v2)


def current(x: float, z: float, direction: int):
    fu, fv = (x / TILE) % 1.0, (z / TILE) % 1.0
    swap = direction % 2
    flip_u = direction // 2
    flip_v = swap ^ flip_u
    u, v = (fv, fu) if swap else (fu, fv)
    if flip_u:
        u = 1.0 - u
    if flip_v:
        v = 1.0 - v
    return u, v


def diff(a, b) -> float:
    du = abs(a[0] - b[0])
    dv = abs(a[1] - b[1])
    du = min(du, 1.0 - du)
    dv = min(dv, 1.0 - dv)
    return max(du, dv)


def main() -> int:
    hfl = parse_hfl(HFL.read_bytes())
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    directions = Counter((value >> 14) & 0x3 for value in hfl["cells"])
    assert hfl["tile_size"] == TILE and hfl["width"] == 51200.0 and hfl["height"] == 51200.0
    assert directions == {0: 65536}, directions
    assert ledger["directions"] == {"0": 65536}, ledger["directions"]
    for name in ("left", "top", "right", "bottom"):
        value = hfl[name]
        assert abs(value / 400.0 - round(value / 400.0)) < 1e-4, (name, value)
    rect_x, rect_z = hfl["left"], hfl["top"]
    print("HFL rect left/top/right/bottom = %.3f/%.3f/%.3f/%.3f; directions=%s"
          % (hfl["left"], hfl["top"], hfl["right"], hfl["bottom"], dict(directions)))

    worst = 0.0
    samples = 0
    for ix in range(0, 256, 7):
        for iz in range(0, 256, 9):
            for ox in (0.01, 0.23, 0.5, 0.77, 0.99):
                for oz in (0.03, 0.31, 0.5, 0.69, 0.97):
                    x = ix * TILE + ox * TILE
                    z = iz * TILE + oz * TILE
                    worst = max(worst, diff(original(x, z, 0, rect_x, rect_z),
                                            current(x, z, 0)))
                    samples += 1
    print("103 dir=0: cells=65536, samples=%d, max_abs_diff=%.3e" % (samples, worst))
    assert worst < 1e-9

    worst_all = 0.0
    for direction in range(4):
        for ix in range(-3, 4):
            for iz in range(-3, 4):
                for ox in (0.0, 0.01, 0.25, 0.5, 0.75, 0.99):
                    for oz in (0.0, 0.03, 0.25, 0.5, 0.75, 0.97):
                        x = ix * TILE + ox * TILE
                        z = iz * TILE + oz * TILE
                        worst_all = max(worst_all, diff(original(x, z, direction, rect_x, rect_z),
                                                         current(x, z, direction)))
    print("all dirs 0..3, odd/even/negative cells: max_abs_diff=%.3e" % worst_all)
    assert worst_all < 1e-9

    odd_rect = diff(original(5 * TILE + 0.25 * TILE, 2 * TILE + 0.6 * TILE, 0, 200.0, 0.0),
                    current(5 * TILE + 0.25 * TILE, 2 * TILE + 0.6 * TILE, 0))
    print("control: odd rect_x=200 would differ by %.3f" % odd_rect)
    assert odd_rect > 0.1

    print("GROUND_SAMPLING_AUDIT: PASS (current local frac+swap/flip == original parity+MIRROR+R)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
