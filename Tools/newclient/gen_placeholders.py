"""Generate the original placeholder source set for the LXJNewClient prototype.

Everything written here is original, procedural placeholder material.  No
bytes are copied from the original game.  Re-running the script is idempotent
and rewrites the source files and Assets/NewClient/manifest.json.

  py Tools/newclient/gen_placeholders.py
  py Tools/newclient/validate_sources.py
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
import sys
import wave
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "SourceArt" / "NewClient"
MANIFEST = ROOT / "Assets" / "NewClient" / "manifest.json"
LICENSE_REL = "SourceArt/NewClient/Licenses/ORIGINAL-PLACEHOLDER.txt"
LICENSE = {
    "code": "ORIGINAL-PROJECT-PLACEHOLDER",
    "holder": "LingXuJie project - original procedural placeholder",
    "proof": LICENSE_REL,
}
GAME_ROOT = "/Game/NewClient"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# PNG writer + procedural original textures
# ---------------------------------------------------------------------------

def write_png(path: Path, width: int, height: int, pixel):
    rows = []
    for y in range(height):
        row = bytearray([0])  # filter: None
        for x in range(width):
            row.extend(pixel(x, y, width, height))
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(kind: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(kind + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit RGB
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def _hash(x: int, y: int, seed: int) -> float:
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def _clamp(v):
    return max(0, min(255, int(v)))


def tex_floor(x, y, w, h):
    # Dark slate flagstones with grout, faint moss and speckle.
    cell = 64
    gx, gy = x % cell, y % cell
    if gx < 3 or gy < 3:
        base = (20, 26, 30)
    else:
        shade = 38 + _hash(x // cell, y // cell, 3) * 14
        vein = math.sin((x + y) * 0.05 + _hash(x // 8, y // 8, 7) * 6.28) * 4
        n = _hash(x, y, 11) * 9 - 4.5
        base = (shade - 6 + n, shade + 4 + n + vein, shade + 10 + n - vein)
    moss = _hash(x // 16, y // 16, 23)
    if moss > 0.86 and gx >= 3 and gy >= 3:
        base = (base[0] + 8, base[1] + 26, base[2] + 6)
    return tuple(_clamp(c) for c in base)


def tex_player(x, y, w, h):
    # Deep teal robe with a woven diamond and fine gold diagonal thread.
    weave = (x + y) % 2
    base = [20 + weave * 3, 92 + weave * 4, 102 + weave * 5]
    if ((x - y) % 64) in (0, 1, 2):
        base = [182, 149, 80]
    elif ((x + y) % 64) in (0, 1):
        base = [52, 130, 138]
    n = _hash(x, y, 5) * 8 - 4
    return tuple(_clamp(c + n) for c in base)


def tex_target(x, y, w, h):
    # Crimson lacquered wood: vertical grain and gold binding bands.
    grain = math.sin(x * 0.32 + math.sin(y * 0.04) * 2.0 + _hash(x // 6, y // 24, 2) * 2.0) * 10
    n = _hash(x, y, 17) * 8 - 4
    base = [118 + grain + n, 42 + grain * 0.5 + n, 36 + grain * 0.4 + n]
    if y % 128 < 5 or y % 128 > 122:
        base = [184 + n, 146 + n, 78 + n]
    return tuple(_clamp(c) for c in base)


def tex_pillar(x, y, w, h):
    # Ochre timber column with grain, soot streaks and bronze end bands.
    grain = math.sin(x * 0.45 + math.sin(y * 0.03) * 2.5 + _hash(x // 5, y // 30, 31) * 2.2) * 9
    n = _hash(x, y, 29) * 7 - 3.5
    base = [122 + grain + n, 80 + grain * 0.7 + n, 48 + grain * 0.5 + n]
    if y < 16 or y > h - 17:
        base = [176 + n, 140 + n, 72 + n]
    elif (y // 32) % 4 == 0 and _hash(x // 12, y // 32, 41) > 0.93:
        base = [base[0] - 24, base[1] - 16, base[2] - 8]
    return tuple(_clamp(c) for c in base)


TEXTURES = [
    ("T_NXJ_Floor_BaseColor", "floor", tex_floor),
    ("T_NXJ_Player_BaseColor", "player", tex_player),
    ("T_NXJ_Target_BaseColor", "target", tex_target),
    ("T_NXJ_Pillar_BaseColor", "pillar", tex_pillar),
]


# ---------------------------------------------------------------------------
# WAV: short original talisman-swing placeholder
# ---------------------------------------------------------------------------

def write_wav(path: Path):
    rate = 44100
    seconds = 0.28
    frames = int(rate * seconds)
    out = bytearray()
    for i in range(frames):
        t = i / rate
        env = math.exp(-t * 14.0) * min(1.0, i / 120.0)
        sweep = 470.0 - 1500.0 * t
        tone = math.sin(2 * math.pi * sweep * t)
        overtone = 0.35 * math.sin(2 * math.pi * sweep * 2.01 * t)
        noise = (_hash(i, 3, 53) * 2 - 1) * 0.35 * math.exp(-t * 36.0)
        sample = max(-1.0, min(1.0, (tone + overtone) * 0.42 + noise)) * env
        out.extend(struct.pack("<h", int(sample * 32000)))
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(out))


# ---------------------------------------------------------------------------
# glTF 2.0 writer with simple procedural box meshes
# ---------------------------------------------------------------------------

def box_ue(center, half):
    """Return 6 faces for a UE-space box converted to glTF (Y-up, RH).

    UE (X forward, Y right, Z up) -> glTF (X, Z, -Y).  Winding is CCW in glTF
    so Interchange converts it to the engine's left-handed winding.
    """
    cx, cy, cz = center
    hx, hy, hz = half
    # gltf center / half extents (x, y_up, z)
    gx, gy, gz = cx, cz, -cy
    sx, sy, sz = hx, hz, hy
    x0, x1 = gx - sx, gx + sx
    y0, y1 = gy - sy, gy + sy
    z0, z1 = gz - sz, gz + sz
    faces = [
        ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), (1, 0, 0)),   # +X
        ((x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (x0, y0, z0), (-1, 0, 0)), # -X
        ((x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (0, 1, 0)),  # +Y top
        ((x0, y0, z1), (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (0, -1, 0)), # -Y
        ((x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (x0, y0, z1), (0, 0, 1)),  # +Z
        ((x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (0, 0, -1)), # -Z
    ]
    return faces


def mesh_from_boxes(boxes):
    positions, normals, uvs, indices = [], [], [], []
    for center, half in boxes:
        for (a, b, c, d, n) in box_ue(center, half):
            base = len(positions)
            for corner, uv in zip((a, b, c, d), ((0, 1), (0, 0), (1, 0), (1, 1))):
                positions.append(corner)
                normals.append(n)
                uvs.append(uv)
            indices.extend((base + 0, base + 1, base + 2, base + 0, base + 2, base + 3))
    return positions, normals, uvs, indices


def write_gltf(path: Path, boxes):
    positions_cm, normals, uvs, indices = mesh_from_boxes(boxes)
    # glTF 2.0 positions are in meters; UE works in centimeters. Emit meters so
    # Interchange's default glTF unit conversion yields the intended UE size.
    positions = [(x * 0.01, y * 0.01, z * 0.01) for (x, y, z) in positions_cm]
    blob = bytearray()
    views = []
    accessors = []

    def push(data: bytes, target: int, comp_type: int, count: int, acc_type: str, extra=None):
        while len(blob) % 4:
            blob.append(0)
        offset = len(blob)
        blob.extend(data)
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data), "target": target})
        acc = {"bufferView": len(views) - 1, "componentType": comp_type, "count": count, "type": acc_type}
        if extra:
            acc.update(extra)
        accessors.append(acc)

    pos = b"".join(struct.pack("<3f", *p) for p in positions)
    nrm = b"".join(struct.pack("<3f", *n) for n in normals)
    uv = b"".join(struct.pack("<2f", *t) for t in uvs)
    idx = b"".join(struct.pack("<H", i) for i in indices)
    mins = [min(p[i] for p in positions) for i in range(3)]
    maxs = [max(p[i] for p in positions) for i in range(3)]
    push(pos, 34962, 5126, len(positions), "VEC3", {"min": mins, "max": maxs})
    push(nrm, 34962, 5126, len(normals), "VEC3")
    push(uv, 34962, 5126, len(uvs), "VEC2")
    push(idx, 34963, 5123, len(indices), "SCALAR")
    while len(blob) % 4:
        blob.append(0)

    path.parent.mkdir(parents=True, exist_ok=True)
    bin_path = path.with_suffix(".bin")
    bin_path.write_bytes(bytes(blob))
    gltf = {
        "asset": {"version": "2.0", "generator": "LingXuJie original procedural placeholder"},
        "scene": 0,
        "scenes": [{"nodes": [0], "name": path.stem}],
        "nodes": [{"mesh": 0, "name": path.stem}],
        "meshes": [{
            "name": path.stem,
            "primitives": [{
                "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
                "indices": 3,
            }],
        }],
        "accessors": accessors,
        "bufferViews": views,
        "buffers": [{"uri": bin_path.name, "byteLength": len(blob)}],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(gltf, indent=2) + "\n", encoding="utf-8")


PLAYER_BOXES = [
    ((0, 0, 44), (15, 20, 44)),        # robe / skirt
    ((0, 0, 105), (17, 21, 18)),       # torso
    ((0, 0, 149), (12, 12, 13)),       # head
    ((0, 0, 168), (6, 6, 5)),          # hair bun
    ((13, 0, 149), (1.5, 8, 6)),       # face plate -> front is +X
    ((0, -29, 106), (7, 6, 27)),       # left sleeve
    ((0, 29, 106), (7, 6, 27)),        # right sleeve
    ((0, -24, 127), (9, 9, 5)),        # left shoulder
    ((0, 24, 127), (9, 9, 5)),         # right shoulder
    ((0, 0, 90), (18, 22, 4)),         # sash
    ((-22, 0, 118), (3, 5, 48)),       # sheathed sword on the back
    ((8, 11, 4), (11, 7, 4)),          # left boot
    ((8, -11, 4), (11, 7, 4)),         # right boot
]

TARGET_BOXES = [
    ((0, 0, 10), (30, 30, 10)),        # pedestal
    ((0, 0, 21), (24, 24, 2)),         # pedestal step
    ((0, 0, 72), (18, 18, 50)),        # torso post
    ((0, 0, 110), (48, 10, 7)),        # shoulder crossbar
    ((0, -46, 85), (10, 8, 20)),       # left hanging arm
    ((0, 46, 85), (10, 8, 20)),        # right hanging arm
    ((0, 0, 138), (16, 16, 14)),       # head
    ((0, 0, 158), (7, 7, 6)),          # finial
]

PILLAR_BOXES = [
    ((0, 0, 15), (40, 40, 15)),        # plinth
    ((0, 0, 34), (34, 34, 5)),         # base molding
    ((0, 0, 137), (24, 24, 100)),      # shaft
    ((0, 0, 244), (36, 36, 8)),        # capital
    ((0, 0, 263), (50, 50, 11)),       # bracket / roof cap
    ((0, 0, 281), (36, 36, 7)),        # roof ridge
]

MESHES = [
    ("SM_NXJ_Player", PLAYER_BOXES, "/Game/NewClient/Materials/M_NXJ_Player"),
    ("SM_NXJ_Target", TARGET_BOXES, "/Game/NewClient/Materials/M_NXJ_Target"),
    ("SM_NXJ_Pillar", PILLAR_BOXES, "/Game/NewClient/Materials/M_NXJ_Pillar"),
]

FLOOR_BOXES = []
for ix in range(8):
    for iy in range(8):
        FLOOR_BOXES.append(((-875 + ix * 250, -875 + iy * 250, -6), (125, 125, 6)))
MESHES.append(("SM_NXJ_ArenaFloor", FLOOR_BOXES, "/Game/NewClient/Materials/M_NXJ_Floor"))


MATERIALS = [
    ("M_NXJ_Floor", "T_NXJ_Floor_BaseColor", 0.92),
    ("M_NXJ_Player", "T_NXJ_Player_BaseColor", 0.68),
    ("M_NXJ_Target", "T_NXJ_Target_BaseColor", 0.78),
    ("M_NXJ_Pillar", "T_NXJ_Pillar_BaseColor", 0.85),
]

PLAYER_CONFIG = {
    "schema": 1,
    "max_health": 120.0,
    "move_speed": 520.0,
    "attack_damage": 24.0,
    "attack_interval": 0.7,
    "attack_range": 260.0,
    "mesh": "/Game/NewClient/Environment/SM_NXJ_Player.SM_NXJ_Player",
    "attack_sound": "/Game/NewClient/Audio/SFX_NXJ_Attack.SFX_NXJ_Attack",
}

TARGET_CONFIG = {
    "schema": 1,
    "max_health": 72.0,
    "respawn_delay": 2.0,
    "counterattack_damage": 8.0,
    "counterattack_interval": 1.2,
    "counterattack_range": 190.0,
    "mesh": "/Game/NewClient/Environment/SM_NXJ_Target.SM_NXJ_Target",
}

INPUT_ACTIONS = [
    ("IA_NXJ_Move", "Axis2D"),
    ("IA_NXJ_Attack", "Boolean"),
    ("IA_NXJ_Save", "Boolean"),
    ("IA_NXJ_Load", "Boolean"),
    ("IA_NXJ_Reset", "Boolean"),
]

INPUT_MAPPING = {
    "schema": 1,
    "context": "IMC_NXJ_Default",
    "mappings": [
        {"action": "IA_NXJ_Move", "key": "W", "modifiers": ["swizzle_y"]},
        {"action": "IA_NXJ_Move", "key": "S", "modifiers": ["swizzle_y", "negate_y"]},
        {"action": "IA_NXJ_Move", "key": "A", "modifiers": ["negate_x"]},
        {"action": "IA_NXJ_Move", "key": "D", "modifiers": []},
        {"action": "IA_NXJ_Attack", "key": "LeftMouseButton", "modifiers": []},
        {"action": "IA_NXJ_Attack", "key": "SpaceBar", "modifiers": []},
        {"action": "IA_NXJ_Save", "key": "F5", "modifiers": []},
        {"action": "IA_NXJ_Load", "key": "F9", "modifiers": []},
        {"action": "IA_NXJ_Reset", "key": "R", "modifiers": []},
    ],
}

MAP_CONFIG = {
    "schema": 1,
    "map": "L_NewClient_Arena",
    "game_mode": "/Script/LXJNewClient.NXJGameMode",
    "lighting": "spawned by NXJGameMode (no baked lighting)",
}


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def asset_entry(asset_id, kind, source: Path, ue_path, importer, **extra):
    entry = {
        "id": asset_id,
        "kind": kind,
        "source": rel(source),
        "source_sha256": sha256(source),
        "ue_path": ue_path,
        "importer": importer,
        "license": LICENSE,
        "origin": "original_placeholder",
        "replace_status": "placeholder",
    }
    entry.update(extra)
    return entry


def main() -> int:
    SRC.mkdir(parents=True, exist_ok=True)
    lic_path = ROOT / LICENSE_REL
    lic_path.parent.mkdir(parents=True, exist_ok=True)
    lic_path.write_text(
        "LXJNewClient original placeholder asset notice\n"
        "=================================================\n"
        "Every mesh, texture, sound, data file and input/map config under\n"
        "SourceArt/NewClient was generated procedurally by\n"
        "Tools/newclient/gen_placeholders.py for this project.\n"
        "No asset or bytes come from the original game client.\n"
        "These are minimal placeholders intended for replacement before release.\n",
        encoding="utf-8",
    )

    assets = []

    # 1) textures
    for name, _label, fn in TEXTURES:
        path = SRC / "Textures" / f"{name}.png"
        write_png(path, 256, 256, fn)
        assets.append(asset_entry(
            name, "texture", path, f"{GAME_ROOT}/Textures/{name}",
            "texture_factory", params={"width": 256, "height": 256, "format": "PNG-RGB8"}))

    # 2) materials (built by Python MaterialEditingLibrary)
    mat_json = SRC / "Materials"
    for mat_name, tex_name, roughness in MATERIALS:
        path = mat_json / f"{mat_name}.json"
        write_json(path, {
            "schema": 1,
            "material": mat_name,
            "base_color_texture": f"{GAME_ROOT}/Textures/{tex_name}.{tex_name}",
            "roughness": roughness,
            "two_sided": True,
        })
        assets.append(asset_entry(
            mat_name, "material", path, f"{GAME_ROOT}/Materials/{mat_name}",
            "python_build_script", material_name=mat_name,
            base_color_texture=f"{GAME_ROOT}/Textures/{tex_name}.{tex_name}",
            roughness=roughness, two_sided=True))

    # 3) static meshes
    for name, boxes, material in MESHES:
        path = SRC / "Meshes" / f"{name}.gltf"
        write_gltf(path, boxes)
        assets.append(asset_entry(
            name, "static_mesh", path, f"{GAME_ROOT}/Environment/{name}",
            "interchange_gltf", material=material,
            box_count=len(boxes),
            source_units="meters (glTF 2.0)",
            bounds_note="pivot at foot/base; +Z up in UE source convention"))

    # 4) sound
    sound = SRC / "Audio" / "SFX_NXJ_Attack.wav"
    write_wav(sound)
    assets.append(asset_entry(
        "SFX_NXJ_Attack", "sound", sound,
        f"{GAME_ROOT}/Audio/SFX_NXJ_Attack",
        "sound_factory", params={"channels": 1, "sample_rate": 44100, "bit_depth": 16}))

    # 5) data assets
    da_dir = SRC / "Data"
    for da_name, cfg in (("DA_NXJ_Player", PLAYER_CONFIG), ("DA_NXJ_Target", TARGET_CONFIG)):
        path = da_dir / f"{da_name}.json"
        write_json(path, cfg)
        assets.append(asset_entry(
            da_name, "data_asset", path, f"{GAME_ROOT}/Data/{da_name}",
            "data_asset", data_asset_class=("NXJPlayerData" if "Player" in da_name else "NXJTargetData")))

    # 6) input actions + mapping context
    in_dir = SRC / "Input"
    for ia_name, value_type in INPUT_ACTIONS:
        path = in_dir / f"{ia_name}.json"
        write_json(path, {"schema": 1, "action": ia_name, "value_type": value_type})
        assets.append(asset_entry(
            ia_name, "input_action", path, f"{GAME_ROOT}/Input/{ia_name}",
            "python_build_script", value_type=value_type))
    imc_path = in_dir / "IMC_NXJ_Default.json"
    write_json(imc_path, INPUT_MAPPING)
    assets.append(asset_entry(
        "IMC_NXJ_Default", "input_mapping", imc_path,
        f"{GAME_ROOT}/Input/IMC_NXJ_Default",
        "python_build_script", context="IMC_NXJ_Default"))

    # 7) map
    map_path = SRC / "Maps" / "L_NewClient_Arena.json"
    write_json(map_path, MAP_CONFIG)
    assets.append(asset_entry(
        "L_NewClient_Arena", "map", map_path,
        f"{GAME_ROOT}/Maps/L_NewClient_Arena",
        "python_build_script", game_mode=MAP_CONFIG["game_mode"]))

    manifest = {
        "schema_version": 1,
        "generator": "Tools/newclient/gen_placeholders.py",
        "note": "Original procedural placeholder set for the LXJNewClient prototype; not release art.",
        "assets": assets,
    }
    write_json(MANIFEST, manifest)

    print(f"GEN: wrote {len(TEXTURES)} textures, {len(MATERIALS)} material specs, "
          f"{len(MESHES)} glTF meshes, 1 WAV, 2 data assets, {len(INPUT_ACTIONS)} input actions, "
          f"1 mapping context, 1 map config")
    print(f"GEN: manifest entries = {len(assets)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
