"""LXJ-513: export the creation-preview weapon models (rows 0-5) as X-mirrored glTFs.

The creation screen's six weapon rows come from the fixed client's ItemList col32 -> ModList_M/W
(the same rule Tools/creation_part_lists.py uses) and AppearanceManager::ShowWeapon (Part3DType 1
takes the `PartType != -1 && PartType != 3` branch):

    row 0 剑   gum    M 11210    W w11210    static, Bone_R (LXJ-517 male SM_CreationWeaponSwordM; LXJ-520 female SM_CreationWeaponSwordW)
    row 1 拳   kwon   M 13210    W w13210    skinned (96 bones), Bone_R (+ missing _L variant)
    row 2 刀   do     M 15210    W w15210    static, Bone_R
    row 3 枪   chang  M 17250    W w_17250   static, Bone_R
    row 4 弓   gung   M 19210    W w19210    static, Bone_L
    row 5 暗器 amki   M 21210_r + 21210_l, W w21210_r + w21210_l   static, Bip01 R/L Forearm

LXJ-517: the static weapons are exported in the attach bone's LOCAL space (raw * inverse(node_matrix),
origin at the bone, no vertex-mean centring). The client draws an attached object as
raw * inverse(node_matrix) * attach-bone result matrix (CBaseObject::SetFrame +
CMeshObject::ResetTransform/CommitDevice; GXObject::PostAttach stores the bone result matrix). A
model-space (mean-centred) mesh attached to the UE bone at identity came out rotated ~90 deg and
30 cm off the grip. LXJ-520: the female sword w11210 (190 verts, 310 tris, gum2 x2, z length 115 cm
vs 11210's 157 cm) uses the same bone-local rule as its own source; its node_matrix is NOT equal
to the female rig's Bip01 R Hand bind (unlike w_17250/w21210_r/l), so the client formula is applied
to the stored matrix verbatim rather than substituting a bone bind.

Every model is reflected across X (export_mod_anim_gltf.mirror_gltf_x, LXJ-512): the .mod sources
are left-handed and Interchange's right-to-left-handed conversion would otherwise show the model as
the mirror image of the client. Static models go through replica_model_gltf.build_model
(bone_local=True) and the same mirror pass; the skinned 拳 pair goes through export_mod_anim_gltf.py
--mirror-x with the stand_default clip so its 96-bone rig is the same node layout as the creation
parts and Leader Pose can match bones by name.

    py Tools/export_creation_weapons.py
    py Tools/export_creation_weapons.py --check   # verify 14 glTFs + mirror + bone-local math

Output: Assets/Moxiang/ue_import/batch/creation_weapons/<stem>.gltf + .bin
Tools/build_creation_weapons.py imports them through the official Interchange path.
"""

import glob
import json
import os
import struct
import subprocess
import sys
import tempfile

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(PROJECT, "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import export_mod_anim_gltf as exporter  # noqa: E402
import lxj_sources  # noqa: E402
import replica_model_gltf as replica  # noqa: E402

OUT = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "batch", "creation_weapons")
EXPORTER = os.path.join(TOOLS, "export_mod_anim_gltf.py")
CLIP = "stand_default"

# stem, row, sex, kind, asset name (the UE asset Tools/build_creation_weapons.py imports)
WEAPONS = (
    {"stem": "11210", "row": 0, "sex": "male", "kind": "static", "asset": "SM_CreationWeaponSwordM"},
    {"stem": "w11210", "row": 0, "sex": "female", "kind": "static", "asset": "SM_CreationWeaponSwordW"},
    {"stem": "13210", "row": 1, "sex": "male", "kind": "skeletal", "asset": "SK_CreationWeaponKwonM"},
    {"stem": "w13210", "row": 1, "sex": "female", "kind": "skeletal", "asset": "SK_CreationWeaponKwonW"},
    {"stem": "15210", "row": 2, "sex": "male", "kind": "static", "asset": "SM_CreationWeaponDoM"},
    {"stem": "w15210", "row": 2, "sex": "female", "kind": "static", "asset": "SM_CreationWeaponDoW"},
    {"stem": "17250", "row": 3, "sex": "male", "kind": "static", "asset": "SM_CreationWeaponChangM"},
    {"stem": "w_17250", "row": 3, "sex": "female", "kind": "static", "asset": "SM_CreationWeaponChangW"},
    {"stem": "19210", "row": 4, "sex": "male", "kind": "static", "asset": "SM_CreationWeaponGungM"},
    {"stem": "w19210", "row": 4, "sex": "female", "kind": "static", "asset": "SM_CreationWeaponGungW"},
    {"stem": "21210_r", "row": 5, "sex": "male", "kind": "static", "asset": "SM_CreationWeaponAmkiRM"},
    {"stem": "21210_l", "row": 5, "sex": "male", "kind": "static", "asset": "SM_CreationWeaponAmkiLM"},
    {"stem": "w21210_r", "row": 5, "sex": "female", "kind": "static", "asset": "SM_CreationWeaponAmkiRW"},
    {"stem": "w21210_l", "row": 5, "sex": "female", "kind": "static", "asset": "SM_CreationWeaponAmkiLW"},
)


def gltf_path(stem):
    return os.path.join(OUT, stem + ".gltf")


def bin_path(stem):
    return os.path.join(OUT, stem + ".bin")


def clip_path(name):
    """Project extraction first, then the fixed research extraction (read-only)."""
    found = lxj_sources.sources.anm(name)
    if found:
        return found
    research = os.path.join(lxj_sources.LEGACY_STUDY, "extracted")
    matches = []
    for root in sorted(glob.glob(os.path.join(research, "*"))):
        candidate = os.path.join(root, name + ".anm")
        if os.path.isfile(candidate):
            matches.append(candidate)
    if len(matches) == 1:
        return matches[0]
    if not matches:
        return None
    raise SystemExit("ambiguous clip %s: %s" % (name, matches))


def source_mod(spec):
    path = lxj_sources.sources.mod(spec["stem"])
    if not path:
        raise SystemExit("%s: source %s.mod not found (%s)"
                         % (spec["stem"], spec["stem"], lxj_sources.sources.describe()))
    return path


def write_gltf(stem, gltf, blob):
    os.makedirs(OUT, exist_ok=True)
    with open(bin_path(stem), "wb") as handle:
        handle.write(blob)
    gltf["buffers"][0]["uri"] = stem + ".bin"
    with open(gltf_path(stem), "w", encoding="utf-8") as handle:
        json.dump(gltf, handle, indent=1)


def build_raw(spec):
    """Unmirrored glTF of one weapon model, built in memory (static) or in a temp folder (skeletal)."""
    path = source_mod(spec)
    if spec["kind"] == "static":
        gltf, blob, _stats = replica.build_model(replica.parse_mod(path), spec["stem"], bone_local=True)
        return gltf, blob
    clip = clip_path(CLIP)
    if not clip:
        raise SystemExit("clip %s.anm not found" % CLIP)
    temp = tempfile.mkdtemp(prefix="lxj513_unmirrored_")
    out = os.path.join(temp, spec["stem"] + ".gltf")
    result = subprocess.run([sys.executable, EXPORTER, path, clip, out], capture_output=True, text=True)
    if result.returncode != 0 or not os.path.exists(out):
        raise SystemExit("%s: raw export failed:\n%s\n%s"
                         % (spec["stem"], result.stdout[-800:], result.stderr[-400:]))
    with open(out, encoding="utf-8") as handle:
        gltf = json.load(handle)
    with open(os.path.join(temp, spec["stem"] + ".bin"), "rb") as handle:
        blob = handle.read()
    return gltf, blob


def export_model(spec):
    stem = spec["stem"]
    path = source_mod(spec)
    if spec["kind"] == "static":
        gltf, blob, _stats = replica.build_model(replica.parse_mod(path), stem, bone_local=True)
        blob = exporter.mirror_gltf_x(gltf, blob)
        write_gltf(stem, gltf, blob)
        print("  %-10s static   %-22s %d prim(s)  %s" % (
            stem, spec["asset"], sum(len(m["primitives"]) for m in gltf["meshes"]),
            ", ".join(m["name"] for m in gltf.get("materials", []))))
        return True
    clip = clip_path(CLIP)
    if not clip:
        print("  %-10s FAILED: %s.anm not found" % (stem, CLIP))
        return False
    os.makedirs(OUT, exist_ok=True)
    result = subprocess.run(
        [sys.executable, EXPORTER, path, clip, gltf_path(stem), "--mirror-x"],
        capture_output=True, text=True)
    if result.returncode != 0 or "mirror-x:" not in result.stdout or not os.path.exists(gltf_path(stem)):
        print("  %-10s FAILED" % stem)
        for line in (result.stdout + result.stderr).strip().splitlines()[-6:]:
            print("      %s" % line)
        return False
    with open(gltf_path(stem), encoding="utf-8") as handle:
        gltf = json.load(handle)
    joints = len(gltf["skins"][0]["joints"]) if gltf.get("skins") else 0
    print("  %-10s skeletal %-22s joints=%d anims=%d  %s" % (
        stem, spec["asset"], joints, len(gltf.get("animations", [])),
        ", ".join(m["name"] for m in gltf.get("materials", []))))
    return True


# ---------------------------------------------------------------- mirror check

def _values(gltf, blob, index):
    values, _ncomp = replica.accessor_values(gltf, blob, index)
    return values


def _close(a, b, tol=1e-4):
    return abs(a - b) <= tol


def mirror_problems(stem, raw_gltf, raw_blob, gltf, blob):
    """Check the mirrored glTF is S = diag(-1, 1, 1) applied to the raw build."""
    problems = []
    if len(gltf.get("nodes", [])) != len(raw_gltf.get("nodes", [])):
        problems.append("node count")
    if len(gltf.get("meshes", [])) != len(raw_gltf.get("meshes", [])):
        problems.append("mesh count")
    seen = set()
    max_pos = max_nrm = 0.0
    for mesh_m, mesh_r in zip(gltf.get("meshes", []), raw_gltf.get("meshes", [])):
        if len(mesh_m["primitives"]) != len(mesh_r["primitives"]):
            problems.append("%s primitive count" % mesh_m.get("name"))
            continue
        for prim_m, prim_r in zip(mesh_m["primitives"], mesh_r["primitives"]):
            attrs_m, attrs_r = prim_m["attributes"], prim_r["attributes"]
            for key in ("POSITION", "NORMAL"):
                if attrs_m.get(key) != attrs_r.get(key):
                    problems.append("%s accessor index differs" % key)
                if attrs_m[key] in seen:
                    continue
                seen.add(attrs_m[key])
                vm, vr = _values(gltf, blob, attrs_m[key]), _values(raw_gltf, raw_blob, attrs_r[key])
                if len(vm) != len(vr):
                    problems.append("%s count" % key)
                    continue
                for a, b in zip(vm, vr):
                    err = max(abs(a[0] + b[0]), abs(a[1] - b[1]), abs(a[2] - b[2]))
                    if key == "POSITION":
                        max_pos = max(max_pos, err)
                    else:
                        max_nrm = max(max_nrm, err)
                if key == "POSITION":
                    acc_r = raw_gltf["accessors"][attrs_r[key]]
                    acc_m = gltf["accessors"][attrs_m[key]]
                    if acc_r.get("min") and acc_r.get("max"):
                        ok = (acc_m["min"][0] == -acc_r["max"][0] and acc_m["max"][0] == -acc_r["min"][0]
                              and acc_m["min"][1:] == acc_r["min"][1:] and acc_m["max"][1:] == acc_r["max"][1:])
                        if not ok:
                            problems.append("%s accessor min/max not reflected" % key)
            if "indices" in prim_m:
                im, ir = prim_m["indices"], prim_r["indices"]
                if im in seen:
                    continue
                seen.add(im)
                vi, vr = _values(gltf, blob, im), _values(raw_gltf, raw_blob, ir)
                swapped = len(vi) == len(vr) and all(
                    vi[k] == vr[k] and vi[k + 1] == vr[k + 2] and vi[k + 2] == vr[k + 1]
                    for k in range(0, len(vi) - 2, 3))
                if not swapped:
                    problems.append("indices winding not reversed")
    if max_pos > 1e-4:
        problems.append("POSITION max err %.6f" % max_pos)
    if max_nrm > 1e-4:
        problems.append("NORMAL max err %.6f" % max_nrm)
    for node_m, node_r in zip(gltf.get("nodes", []), raw_gltf.get("nodes", [])):
        tm, tr = node_m.get("translation"), node_r.get("translation")
        if (tm is None) != (tr is None) or (tm is not None and (
                not _close(tm[0], -tr[0], 1e-6) or not _close(tm[1], tr[1], 1e-6) or not _close(tm[2], tr[2], 1e-6))):
            problems.append("node %s translation" % node_r.get("name"))
        rm, rr = node_m.get("rotation"), node_r.get("rotation")
        if (rm is None) != (rr is None) or (rm is not None and (
                not _close(rm[0], rr[0], 1e-6) or not _close(rm[1], -rr[1], 1e-6)
                or not _close(rm[2], -rr[2], 1e-6) or not _close(rm[3], rr[3], 1e-6))):
            problems.append("node %s rotation" % node_r.get("name"))
    for skin_m, skin_r in zip(gltf.get("skins", []), raw_gltf.get("skins", [])):
        if "inverseBindMatrices" in skin_r:
            im, ir = skin_m["inverseBindMatrices"], skin_r["inverseBindMatrices"]
            vm, vr = _values(gltf, blob, im), _values(raw_gltf, raw_blob, ir)
            for a, b in zip(vm, vr):
                expect = [-b[k] if ((k % 4 == 0) != (k // 4 == 0)) else b[k] for k in range(16)]
                if any(not _close(x, y, 1e-5) for x, y in zip(a, expect)):
                    problems.append("IBM not conjugated")
                    break
    for anim_m, anim_r in zip(gltf.get("animations", []), raw_gltf.get("animations", [])):
        for chan_m, chan_r in zip(anim_m.get("channels", []), anim_r.get("channels", [])):
            path = chan_r.get("target", {}).get("path")
            out_m = anim_m["samplers"][chan_m["sampler"]]["output"]
            out_r = anim_r["samplers"][chan_r["sampler"]]["output"]
            if out_m in seen:
                continue
            seen.add(out_m)
            vm, vr = _values(gltf, blob, out_m), _values(raw_gltf, raw_blob, out_r)
            if path == "translation":
                if any(not _close(a[0], -b[0], 1e-5) or not _close(a[1], b[1], 1e-5)
                       or not _close(a[2], b[2], 1e-5) for a, b in zip(vm, vr)):
                    problems.append("animation translation track not reflected")
            elif path == "rotation":
                if any(not _close(a[0], b[0], 1e-5) or not _close(a[1], -b[1], 1e-5)
                       or not _close(a[2], -b[2], 1e-5) or not _close(a[3], b[3], 1e-5)
                       for a, b in zip(vm, vr)):
                    problems.append("animation rotation track not conjugated")
    return problems, max_pos, max_nrm


# ---------------------------------------------------------------- bone-local check (LXJ-517)

def _expected_bone_local(stem):
    """Independent expectation: per mesh object raw * inverse(node_matrix), converted with the
    exporter's axis map and X-mirrored like the exported file (does not call build_model)."""
    parsed = replica.parse_mod(source_mod({"stem": stem}))
    expected = []
    for mesh in parsed["objects"]:
        if mesh["marker"] != replica.MOD_MESH_MARKER:
            continue
        inverse = replica._invert_affine(list(mesh["node_matrix"]))
        if inverse is None:
            return None
        for p in mesh["positions"]:
            local = (
                p[0] * inverse[0] + p[1] * inverse[4] + p[2] * inverse[8] + inverse[12],
                p[0] * inverse[1] + p[1] * inverse[5] + p[2] * inverse[9] + inverse[13],
                p[0] * inverse[2] + p[1] * inverse[6] + p[2] * inverse[10] + inverse[14],
            )
            g = replica._cp(local)
            expected.append((-g[0], g[1], g[2]))
    return expected


def bone_local_problems(stem, gltf, blob):
    """Exported POSITION values must equal the source bone-local positions (<= 1e-4 m)."""
    expected = _expected_bone_local(stem)
    if expected is None:
        return ["source node_matrix not invertible"], float("inf")
    exported = []
    seen = set()
    for mesh in gltf.get("meshes", []):
        for prim in mesh["primitives"]:
            acc = prim["attributes"]["POSITION"]
            if acc in seen:
                continue
            seen.add(acc)
            exported.extend(_values(gltf, blob, acc))
    if len(exported) != len(expected):
        return ["bone-local vertex count %d != source %d" % (len(exported), len(expected))], float("inf")
    worst = 0.0
    for a, b in zip(exported, expected):
        worst = max(worst, abs(a[0] - b[0]), abs(a[1] - b[1]), abs(a[2] - b[2]))
    problems = []
    if worst > 1e-4:
        problems.append("bone-local max err %.6f m" % worst)
    return problems, worst


def check_model(spec):
    stem = spec["stem"]
    if not os.path.exists(gltf_path(stem)) or not os.path.exists(bin_path(stem)):
        return ["missing %s.gltf/.bin" % stem], 0.0, 0.0, 0.0
    with open(gltf_path(stem), encoding="utf-8") as handle:
        gltf = json.load(handle)
    with open(bin_path(stem), "rb") as handle:
        blob = handle.read()
    raw_gltf, raw_blob = build_raw(spec)
    problems, max_pos, max_nrm = mirror_problems(stem, raw_gltf, raw_blob, gltf, blob)
    bone_local_err = None
    if spec["kind"] == "skeletal":
        joints = len(gltf["skins"][0]["joints"]) if gltf.get("skins") else 0
        if joints != 96:
            problems.append("joints %d != 96" % joints)
        if not gltf.get("animations"):
            problems.append("no animation (expected the exported stand_default clip)")
    else:
        if gltf.get("skins"):
            problems.append("static model has a skin")
        local_problems, bone_local_err = bone_local_problems(stem, gltf, blob)
        problems.extend(local_problems)
    return problems, max_pos, max_nrm, bone_local_err


def main(argv):
    check_only = "--check" in argv
    if check_only:
        failures = 0
        for spec in WEAPONS:
            problems, max_pos, max_nrm, bone_local_err = check_model(spec)
            status = "OK" if not problems else "FAIL: " + "; ".join(problems)
            local_text = "-" if bone_local_err is None else "%.2e" % bone_local_err
            print("  %-10s %-8s %-22s err_pos=%.2e err_nrm=%.2e bone_local=%s  %s" % (
                spec["stem"], spec["kind"], spec["asset"], max_pos, max_nrm, local_text, status))
            if problems:
                failures += 1
        print("CREATION_WEAPONS_EXPORT: %s (%d/%d models)" % (
            "PASS" if not failures else "FAIL", len(WEAPONS) - failures, len(WEAPONS)))
        return 1 if failures else 0

    os.makedirs(OUT, exist_ok=True)
    failures = 0
    for spec in WEAPONS:
        if not export_model(spec):
            failures += 1
    print("")
    print("CREATION_WEAPONS_EXPORT: %s (%d/%d models written to %s)" % (
        "PASS" if not failures else "FAIL", len(WEAPONS) - failures, len(WEAPONS), OUT))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
