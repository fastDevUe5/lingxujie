"""LXJ-696: deterministic original-client boss01 sample conversion (no editor needed).

Reads the clean boss01.chx closure from the extracted client and writes only to the
LXJ696 staging area:
  Assets/Moxiang/ue_import/LXJ696/boss01_stand.gltf + .bin
  Assets/Moxiang/ue_import/LXJ696/boss_mob01.png
  Saved/LXJ696/conversion.json

The conversion itself is the already-verified Tools/export_mod_anim_gltf.py logic; this
driver freezes inputs, checks the CHX declaration, repeats the export to prove byte
determinism, and records the exact source -> glTF -> texture ledger.

    py Tools/lxj696_convert.py

Acceptance:
  LXJ696_CONVERT: PASS bones=66 mesh_blocks=16 primitives=41 verts=4205 tris=1710 animation=boss01_stand channels=52 targets=45 duration=2.000s
"""

import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "Tools")
STUDY = r"C:\Users\tk\Desktop\moxiang-study\extracted"
SRC_DIR = os.path.join(STUDY, "monster")
CHX = os.path.join(SRC_DIR, "boss01.chx")
MOD = os.path.join(SRC_DIR, "boss_01.mod")
ANM = os.path.join(SRC_DIR, "boss01_stand.anm")
DDS = os.path.join(SRC_DIR, "boss_mob01.dds")

OUT_DIR = os.path.join(ROOT, "Assets", "Moxiang", "ue_import", "LXJ696")
LEDGER_DIR = os.path.join(ROOT, "Saved", "LXJ696")
GLTF = os.path.join(OUT_DIR, "boss01_stand.gltf")
BIN = os.path.join(OUT_DIR, "boss01_stand.bin")
PNG = os.path.join(OUT_DIR, "boss_mob01.png")
PNG_SOURCE = os.path.join(ROOT, "Assets", "Moxiang", "textures_png", "boss_mob01.png")
LEDGER = os.path.join(LEDGER_DIR, "conversion.json")
EXPORTER = os.path.join(TOOLS, "export_mod_anim_gltf.py")

EXPECT_BONES = 66
EXPECT_MESH_BLOCKS = 16
EXPECT_MATERIALS = 41
EXPECT_ANIM = "boss01_stand"
EXPECT_CHANNELS = 52
EXPECT_TARGETS = 45


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def png_size(path):
    with open(path, "rb") as handle:
        head = handle.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        raise ValueError("not a PNG: %s" % path)
    return struct.unpack(">II", head[16:24])


def chx_closure():
    raw = open(CHX, "rb").read()
    text = raw.decode("gbk", errors="strict")
    mods = []
    anms = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("*"):
            continue
        low = line.lower()
        if low.endswith(".mod"):
            mods.append(line)
        elif low.endswith(".anm"):
            anms.append(line)
    declared_mods = []
    declared_motion = None
    for raw_line in text.splitlines():
        if raw_line.upper().startswith("*MOD_FILE_NAME"):
            declared_mods.extend(part.strip() for part in raw_line.split("\t") if part.strip().lower().endswith(".mod"))
        if raw_line.upper().startswith("*MOTION_NUM"):
            parts = [part.strip() for part in raw_line.split("\t") if part.strip()]
            declared_motion = int(parts[-1])
    low = text.lower()
    assert "boss_01.mod" in low, "boss01.chx does not declare boss_01.mod"
    assert "boss01_stand.anm" in low, "boss01.chx does not declare boss01_stand.anm"
    return {
        "chx": CHX,
        "chx_sha256": hashlib.sha256(raw).hexdigest(),
        "declared_mod_count": len(declared_mods),
        "declared_mod_names": declared_mods,
        "declared_motion_count": declared_motion,
        "motion_anm_occurrences": len(anms),
        "stand_anm_occurrences": sum(1 for name in anms if name.lower() == EXPECT_ANIM + ".anm"),
        "unique_anm_count": len({name.lower() for name in anms}),
        "declared_anms_present": all(os.path.isfile(os.path.join(SRC_DIR, n)) for n in {name for name in anms}),
    }


def run_exporter(out_path, log_name):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    result = subprocess.run(
        [sys.executable, EXPORTER, MOD, ANM, out_path],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = (result.stdout or "") + (result.stderr or "")
    with open(os.path.join(LEDGER_DIR, log_name), "w", encoding="utf-8") as handle:
        handle.write(log)
    if result.returncode != 0 or not os.path.isfile(out_path):
        raise RuntimeError("exporter failed (%d):\n%s" % (result.returncode, log[-2000:]))
    return log


def gltf_stats(gltf_path, log):
    with open(gltf_path, encoding="utf-8") as handle:
        g = json.load(handle)
    mesh_blocks = 0
    try:
        sys.path.insert(0, TOOLS)
        import export_mod_anim_gltf as E
        mesh_blocks = sum(1 for obj in E.parse_mod(MOD) if obj.get("marker") == E.MOD_MESH_MARKER)
    except Exception as error:  # noqa: BLE001 - stats only; fail clearly below
        raise RuntimeError("could not recount MOD mesh blocks: %r" % error)
    verts = 0
    tris = 0
    primitives = 0
    for mesh in g.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            primitives += 1
            pos = primitive.get("attributes", {}).get("POSITION")
            if pos is not None:
                verts += int(g["accessors"][pos]["count"])
            indices = primitive.get("indices")
            if indices is not None:
                tris += int(g["accessors"][indices]["count"]) // 3
    anims = g.get("animations", [])
    channel_targets = set()
    channel_paths = {}
    duration = 0.0
    key_counts = set()
    for anim in anims:
        for channel in anim.get("channels", []):
            target = channel.get("target", {})
            if target.get("node") is not None:
                channel_targets.add((int(target["node"]), target.get("path")))
            path = target.get("path") or "unknown"
            channel_paths[path] = channel_paths.get(path, 0) + 1
        for sampler in anim.get("samplers", []):
            acc = g["accessors"][sampler["input"]]
            duration = max(duration, float(acc.get("max", [0.0])[0]))
            key_counts.add(int(acc.get("count", 0)))
    joints = 0
    if g.get("skins"):
        joints = len(g["skins"][0].get("joints", []))
    frame = {
        "gltf": gltf_path,
        "bytes": os.path.getsize(gltf_path),
        "sha256": sha256(gltf_path),
        "bin_bytes": os.path.getsize(os.path.join(os.path.dirname(gltf_path), "boss01_stand.bin")),
        "bin_sha256": sha256(os.path.join(os.path.dirname(gltf_path), "boss01_stand.bin")),
        "nodes": len(g.get("nodes", [])),
        "meshes": len(g.get("meshes", [])),
        "mesh_blocks": mesh_blocks,
        "primitives": primitives,
        "verts": verts,
        "tris": tris,
        "joints": joints,
        "materials": len(g.get("materials", [])),
        "material_names": [m.get("name") for m in g.get("materials", [])],
        "animations": len(anims),
        "animation_name": anims[0].get("name") if anims else None,
        "channels": sum(len(a.get("channels", [])) for a in anims),
        "target_nodes": len({node for node, _ in channel_targets}),
        "channel_paths": channel_paths,
        "duration_s": round(duration, 6),
        "key_counts": sorted(key_counts),
    }
    frame["exporter_summary"] = "\n".join(
        line for line in log.splitlines()
        if line.startswith(("anm ", "mod:", "matched bones", "nodes=")) or line.startswith("wrote "))
    return frame


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(LEDGER_DIR, exist_ok=True)
    # Deliberately fixed path logs: remove stale per-run log names.
    for name in os.listdir(LEDGER_DIR):
        if name.startswith("exporter_") and name.endswith(".log"):
            os.remove(os.path.join(LEDGER_DIR, name))

    for path in (CHX, MOD, ANM, DDS):
        if not os.path.isfile(path):
            raise SystemExit("LXJ696_CONVERT: FAIL missing source %s" % path)

    closure = chx_closure()
    if closure["declared_mod_count"] != 1 or closure["declared_motion_count"] != 20:
        raise SystemExit("LXJ696_CONVERT: FAIL CHX declaration %r" % closure)
    if not closure["declared_anms_present"]:
        raise SystemExit("LXJ696_CONVERT: FAIL CHX motion file missing")

    if not os.path.isfile(PNG_SOURCE):
        raise SystemExit("LXJ696_CONVERT: FAIL converted texture missing %s" % PNG_SOURCE)
    shutil.copyfile(PNG_SOURCE, PNG)
    png_w, png_h = png_size(PNG)

    # Export once to the staging path; export a second time to a sibling directory with
    # the exact same basename so glTF URI references stay identical, then compare bytes.
    first_log = run_exporter(GLTF, "exporter_main.log")
    repeat_dir = os.path.join(LEDGER_DIR, "repeat")
    if os.path.isdir(repeat_dir):
        shutil.rmtree(repeat_dir)
    repeat = os.path.join(repeat_dir, "boss01_stand.gltf")
    second_log = run_exporter(repeat, "exporter_repeat.log")
    first_hashes = (sha256(GLTF), sha256(BIN))
    repeat_hashes = (sha256(repeat), sha256(os.path.join(repeat_dir, "boss01_stand.bin")))
    deterministic = first_hashes == repeat_hashes
    shutil.rmtree(repeat_dir)

    frame = gltf_stats(GLTF, first_log)
    frame["source"] = {
        "chx": CHX, "chx_sha256": closure["chx_sha256"],
        "mod": MOD, "mod_bytes": os.path.getsize(MOD), "mod_sha256": sha256(MOD),
        "anm": ANM, "anm_bytes": os.path.getsize(ANM), "anm_sha256": sha256(ANM),
        "dds": DDS, "dds_bytes": os.path.getsize(DDS), "dds_sha256": sha256(DDS),
        "png": PNG, "png_sha256": sha256(PNG), "png_size": [png_w, png_h],
        "png_source": PNG_SOURCE, "png_source_sha256": sha256(PNG_SOURCE),
        "chx_closure": closure,
    }
    frame["deterministic"] = deterministic
    frame["repeat_export_hashes_match"] = deterministic
    frame["status"] = "PASS" if (
        frame["joints"] == EXPECT_BONES
        and frame["mesh_blocks"] == EXPECT_MESH_BLOCKS
        and frame["materials"] == EXPECT_MATERIALS
        and frame["animations"] == 1
        and frame["animation_name"] == EXPECT_ANIM
        and frame["channels"] == EXPECT_CHANNELS
        and frame["target_nodes"] == EXPECT_TARGETS
        and frame["duration_s"] > 0
        and deterministic
    ) else "FAIL"
    with open(LEDGER, "w", encoding="utf-8") as handle:
        json.dump(frame, handle, indent=2, ensure_ascii=False)
        handle.write("\n")

    if frame["status"] != "PASS":
        raise SystemExit(
            "LXJ696_CONVERT: FAIL bones=%s mesh_blocks=%s primitives=%s materials=%s anims=%s channels=%s targets=%s deterministic=%s"
            % (frame["joints"], frame["mesh_blocks"], frame["primitives"], frame["materials"],
               frame["animations"], frame["channels"], frame["target_nodes"], deterministic))
    print("LXJ696_CONVERT: PASS bones=%d mesh_blocks=%d primitives=%d verts=%d tris=%d materials=%d animation=%s channels=%d targets=%d duration=%.3fs deterministic=%s png=%dx%d"
          % (frame["joints"], frame["mesh_blocks"], frame["primitives"], frame["verts"], frame["tris"],
             frame["materials"], frame["animation_name"], frame["channels"], frame["target_nodes"],
             frame["duration_s"], deterministic, png_w, png_h))
    print("LXJ696_CONVERT: ledger=" + LEDGER)
    return 0


if __name__ == "__main__":
    sys.exit(main())
