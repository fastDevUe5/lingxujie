"""LXJ-715 P2-02 original 103 scene props sample: convert -> import -> readback -> map -> ledger -> gates.

All steps are driven from Assets/OriginalClient/manifests/p2-scene-plan.json
(sha-pinned). Every generated artefact stays in the isolated staging roots
(/Game/OriginalClient/P2/scene103, /Game/Maps/OriginalClient/L_OriginalClient_P2Scene,
Assets/OriginalClient/converted/p2/scene103, Saved/OriginalClient/p2-02). The
tool never overwrites P1 / P2-01 packages, never imports materials or textures,
and never claims runtime or original-camera/field-of-view evidence.

Subcommands:
  --convert    deterministic export (2 independent runs) + geometry/bounds/stats checks
  --import     official headless AssetImportTask+Interchange import of the 8 glTFs
  --readback   official headless StaticMeshDescription readback + compare to glTF
  --map        official LevelEditorSubsystem staging map with 36 placements
  --assemble   build the P2-02 ledger from the four evidence files and evaluate it
  --check      re-read + re-audit the ledger; prints the gate line
  --self-test  prove the audit rejects false promotions / context swaps
"""
from __future__ import annotations

import base64
import copy
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "Tools" / "original_import") not in sys.path:
    sys.path.insert(0, str(ROOT / "Tools" / "original_import"))
import p2_character as core  # noqa: E402

CARD = "LXJ-715"
PHASE = "P2"
PLAN_REL = "Assets/OriginalClient/manifests/p2-scene-plan.json"
PLAN_SCHEMA_REL = "Assets/OriginalClient/manifests/p2-scene-plan.schema.json"
LEDGER_REL = "Assets/OriginalClient/manifests/p2-scene-ledger.json"
SCHEMA_REL = "Assets/OriginalClient/manifests/p2-scene-ledger.schema.json"
SOURCE_MANIFEST_REL = core.SOURCE_MANIFEST_REL

EXPORTER_REL = "Tools/original_import/export_p2_scene_gltf.py"
UE_IMPORT_SCRIPT_REL = "Tools/original_import/ue_p2_scene_import.py"
UE_READBACK_SCRIPT_REL = "Tools/original_import/ue_p2_scene_readback.py"
UE_MAP_SCRIPT_REL = "Tools/original_import/ue_p2_scene_map.py"

EVID_ROOT_REL = "Saved/OriginalClient/p2-02"
CONVERT_DIR_REL = EVID_ROOT_REL + "/convert"
IMPORT_DIR_REL = EVID_ROOT_REL + "/import"
READBACK_DIR_REL = EVID_ROOT_REL + "/readback"
MAP_DIR_REL = EVID_ROOT_REL + "/map"
CONVERT_EVIDENCE_REL = CONVERT_DIR_REL + "/convert-evidence.json"
IMPORT_EVIDENCE_REL = IMPORT_DIR_REL + "/import-evidence.json"
READBACK_EVIDENCE_REL = READBACK_DIR_REL + "/readback-evidence.json"
MAP_EVIDENCE_REL = MAP_DIR_REL + "/map-evidence.json"

PLACEHOLDER_MATERIAL_TOKENS = ("worldgridmaterial", "defaultmaterial")
LEDGER_POLICY_KEYS = (
    "staging_only",
    "formal_import_admitted",
    "runtime_claims",
    "import_materials",
    "import_textures",
    "allow_candidate_only",
    "allow_overwrite_existing_assets",
    "max_generated_asset_packages",
    "independent_conversion_runs",
    "byte_for_byte",
    "headless",
    "visible_window",
    "launcher",
    "run_commandlet",
    "import_api",
    "target_root",
    "conversion_output_dir",
    "map_package_path",
)

P2_01_LEDGER_REL = "Assets/OriginalClient/manifests/p2-character-ledger.json"


class GateError(Exception):
    pass


def read_json(rel_or_path):
    path = rel_or_path if isinstance(rel_or_path, Path) else ROOT / rel_or_path
    return core.read_json(path)


def write_json(rel, doc):
    core.write_json(ROOT / rel, doc)


def file_ref(rel: str) -> dict:
    path = ROOT / rel
    if not path.is_file():
        raise GateError("file_ref target missing: %s" % rel)
    return {"path": rel, "sha256": core.sha256_file(path), "byte_size": path.stat().st_size}


def norm_token(text) -> str:
    return "".join(ch for ch in str(text).lower() if ch.isalnum())


def repo_relative(text) -> str:
    """Normalise a path reported by a UE script (absolute or relative) to a repo-relative POSIX path."""
    raw = Path(str(text))
    if raw.is_absolute():
        try:
            return raw.resolve().relative_to(ROOT.resolve()).as_posix()
        except ValueError:
            return raw.as_posix()
    return raw.as_posix()


def plan_schema_check(plan) -> list:
    schema = read_json(PLAN_SCHEMA_REL)
    return ["plan schema: %s" % e for e in core.validate_schema(plan, schema)]


# ------------------------------------------------------------- gltf loaders ---

def load_gltf_inline(gltf_path: Path) -> dict:
    gltf = json.loads(gltf_path.read_text(encoding="utf-8"))
    buffers = gltf.get("buffers") or []
    if len(buffers) != 1:
        raise GateError("expected exactly 1 buffer in %s, got %d" % (gltf_path, len(buffers)))
    uri = str(buffers[0].get("uri", ""))
    prefix = "data:application/octet-stream;base64,"
    if not uri.startswith(prefix):
        raise GateError("buffer is not an inline base64 data URI: %s" % gltf_path)
    try:
        blob = base64.b64decode(uri[len(prefix):], validate=True)
    except Exception as exc:  # noqa: BLE001
        raise GateError("base64 decode failed for %s: %s" % (gltf_path, exc))
    if len(blob) != int(buffers[0].get("byteLength", -1)):
        raise GateError("buffer byteLength mismatch in %s" % gltf_path)
    return {"gltf": gltf, "blob": blob}


def model_arrays(gltf_path: Path) -> dict:
    """Vertex-id ordered arrays in UE space: pos cm, raw UV, triangle index triples."""
    loaded = load_gltf_inline(gltf_path)
    gltf, blob = loaded["gltf"], loaded["blob"]
    materials = gltf.get("materials") or []
    positions: list = []
    uvs: list = []
    triangles: list = []
    slot_names: list = []
    primitive_count = 0
    vbase = 0
    for mesh in gltf.get("meshes") or []:
        for prim in mesh.get("primitives") or []:
            attrs = prim.get("attributes") or {}
            if "POSITION" not in attrs or "TEXCOORD_0" not in attrs:
                raise GateError("primitive missing POSITION/TEXCOORD_0 in %s" % gltf_path)
            pos = core.read_accessor(gltf, blob, attrs["POSITION"])
            uv = core.read_accessor(gltf, blob, attrs["TEXCOORD_0"])
            if "NORMAL" in attrs:
                nrm = core.read_accessor(gltf, blob, attrs["NORMAL"])
                if len(nrm) != len(pos):
                    raise GateError("NORMAL count mismatch in %s" % gltf_path)
            if len(uv) != len(pos):
                raise GateError("TEXCOORD_0 count mismatch in %s" % gltf_path)
            if "indices" in prim:
                idx = [int(i) for i in core.read_accessor(gltf, blob, prim["indices"])]
            else:
                idx = list(range(len(pos)))
            if len(idx) % 3 != 0:
                raise GateError("index count not divisible by 3 in %s" % gltf_path)
            for i in range(len(pos)):
                positions.append([
                    round(float(pos[i][0]) * 100.0, 4),
                    round(float(pos[i][2]) * 100.0, 4),
                    round(float(pos[i][1]) * 100.0, 4),
                ])
                uvs.append([round(float(uv[i][0]), 6), round(float(uv[i][1]), 6)])
            for t in range(0, len(idx), 3):
                triangles.append([vbase + idx[t], vbase + idx[t + 1], vbase + idx[t + 2]])
            mi = prim.get("material")
            if mi is not None:
                name = str(materials[int(mi)].get("name", ""))
                if name not in slot_names:
                    slot_names.append(name)
            vbase += len(pos)
            primitive_count += 1
    return {
        "positions": positions,
        "uvs": uvs,
        "triangles": triangles,
        "slot_names": slot_names,
        "primitive_count": primitive_count,
    }


# ------------------------------------------------------------------ helpers ---

def plan_context() -> dict:
    plan = read_json(PLAN_REL)
    errors = plan_schema_check(plan)
    if errors:
        raise GateError("; ".join(errors))
    if plan.get("runtime_claims") != 0 or plan.get("formal_import_admitted") is not False:
        raise GateError("plan makes forbidden claims")
    policy = plan.get("policy", {})
    if policy.get("staging_only") is not True:
        raise GateError("plan policy is not staging_only")
    return plan


def verify_inputs(plan) -> None:
    source_manifest = read_json(SOURCE_MANIFEST_REL)
    for rel, sha in plan["exporter"].items():
        path = ROOT / rel
        if not path.is_file():
            raise GateError("pinned exporter dependency missing: %s" % rel)
        if core.sha256_file(path) != sha:
            raise GateError("pinned exporter dependency sha mismatch: %s" % rel)
    source_root = Path(str(source_manifest.get("source_root", "")))
    source_map = plan["source_map"]
    for name, ref in plan["input_hashes"].items():
        path = source_root / ref["path"]
        if not path.is_file():
            raise GateError("fixed source missing: %s" % name)
        if core.sha256_file(path) != ref["sha256"] or path.stat().st_size != int(ref["byte_size"]):
            raise GateError("fixed source changed: %s" % name)
    map_path = source_root / source_map["path"]
    if not map_path.is_file() or core.sha256_file(map_path) != source_map["sha256"] or map_path.stat().st_size != int(source_map["byte_size"]):
        raise GateError("fixed source map changed: %s" % source_map["path"])


def verify_conversion(plan) -> dict:
    if not (ROOT / CONVERT_EVIDENCE_REL).is_file():
        raise GateError("missing conversion evidence; run --convert first")
    evidence = read_json(CONVERT_EVIDENCE_REL)
    if evidence.get("ok") is not True:
        raise GateError("conversion evidence is not ok")
    if evidence.get("deterministic") is not True:
        raise GateError("conversion evidence is not deterministic")
    if evidence.get("plan", {}).get("sha256") != core.sha256_file(ROOT / PLAN_REL):
        raise GateError("conversion evidence was produced against another plan")
    models = {m["stem"]: m for m in evidence.get("models", [])}
    for model in plan["models"]:
        m = models.get(model["stem"])
        if m is None:
            raise GateError("conversion evidence missing model %s" % model["stem"])
        if m["gltf"] != model["gltf"]:
            raise GateError("conversion evidence gltf path mismatch for %s" % model["stem"])
        path = ROOT / m["gltf"]
        if not path.is_file() or core.sha256_file(path) != m["sha256"]:
            raise GateError("converted gltf changed since conversion evidence: %s" % m["gltf"])
    return evidence


# ------------------------------------------------------------------ convert ---

def run_exporter(stem: str, out_dir: Path) -> dict:
    proc = subprocess.run(
        [sys.executable, str(ROOT / EXPORTER_REL), stem, str(out_dir)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=600,
    )
    if proc.returncode != 0:
        raise GateError("exporter failed for %s (exit %d): %s" % (stem, proc.returncode, (proc.stderr or proc.stdout)[-1500:]))
    summary = None
    for line in proc.stdout.splitlines():
        if line.startswith("P2_SCENE_EXPORT: OK "):
            payload = line[len("P2_SCENE_EXPORT: OK "):]
            stem_in, _, rest = payload.partition(" ")
            if stem_in != stem:
                raise GateError("exporter summary stem mismatch: %s vs %s" % (stem_in, stem))
            summary = json.loads(rest)
    if summary is None:
        raise GateError("exporter produced no summary line for %s" % stem)
    written = out_dir / (stem + ".gltf")
    if not written.is_file():
        raise GateError("exporter did not write %s" % written)
    actual_sha = core.sha256_file(written)
    if actual_sha != summary.get("sha256") or written.stat().st_size != int(summary.get("bytes", -1)):
        raise GateError("exporter summary does not match written file for %s" % stem)
    return summary


def cmd_convert() -> int:
    plan = plan_context()
    verify_inputs(plan)
    run_root = ROOT / CONVERT_DIR_REL
    run_root.mkdir(parents=True, exist_ok=True)
    runs = []
    for run_index in (1, 2):
        run_dir_rel = "%s/run%d" % (CONVERT_DIR_REL, run_index)
        run_dir = ROOT / run_dir_rel
        run_dir.mkdir(parents=True, exist_ok=True)
        for old in run_dir.glob("*.gltf"):
            old.unlink()
        summaries = []
        for model in plan["models"]:
            summary = run_exporter(model["stem"], run_dir)
            summaries.append({
                "stem": summary["stem"],
                "sha256": summary["sha256"],
                "bytes": summary["bytes"],
                "vertices": summary["vertices"],
                "triangles": summary["triangles"],
                "primitive_count": summary["primitive_count"],
                "material_names": summary["material_names"],
                "material_count": summary["material_count"],
                "bounds_min_m": summary["bounds_min_m"],
                "bounds_max_m": summary["bounds_max_m"],
                "flip_v": summary["flip_v"],
            })
        runs.append({"run": run_index, "dir": run_dir_rel, "summaries": summaries})
    deterministic = runs[0]["summaries"] == runs[1]["summaries"]
    errors: list = []
    if not deterministic:
        for a, b in zip(runs[0]["summaries"], runs[1]["summaries"]):
            if a != b:
                errors.append("run1/run2 differ for %s" % a["stem"])

    model_evidence = []
    for index, model in enumerate(plan["models"]):
        stem = model["stem"]
        src = ROOT / CONVERT_DIR_REL / "run1" / (stem + ".gltf")
        dst_rel = model["gltf"]
        dst = ROOT / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        try:
            arrays = model_arrays(dst)
        except GateError as exc:
            errors.append(str(exc))
            continue
        sha = core.sha256_file(dst)
        run_summary = runs[0]["summaries"][index]
        min_m = [min(p[i] for p in arrays["positions"]) / 100.0 for i in range(3)]
        max_m = [max(p[i] for p in arrays["positions"]) / 100.0 for i in range(3)]
        entry = {
            "stem": stem,
            "source_mod": model.get("source_mod"),
            "source_mod_sha256": model.get("source_mod_sha256"),
            "gltf": dst_rel,
            "sha256": sha,
            "byte_size": dst.stat().st_size,
            "vertices": len(arrays["positions"]),
            "triangles": len(arrays["triangles"]),
            "primitive_count": arrays["primitive_count"],
            "material_names": list(arrays["slot_names"]),
            "material_count": len(arrays["slot_names"]),
            "flip_v": bool(model.get("flip_v")),
            "bounds_min_m": [round(v, 4) for v in min_m],
            "bounds_max_m": [round(v, 4) for v in max_m],
        }
        model_evidence.append(entry)
        if sha != runs[0]["summaries"][index]["sha256"]:
            errors.append("%s final gltf sha != run1 sha" % stem)
        for key, expected_key in (
            ("vertices", "vertices"),
            ("triangles", "triangles"),
            ("primitive_count", "primitive_count"),
            ("material_count", "material_count"),
            ("material_names", "material_names"),
            ("flip_v", "flip_v"),
        ):
            want = model.get(expected_key)
            got = entry.get(key)
            if key == "flip_v":
                if bool(got) != bool(want):
                    errors.append("%s %s mismatch: %r != %r" % (stem, key, got, want))
            elif got != want:
                errors.append("%s %s mismatch: %r != %r" % (stem, key, got, want))
        if bool(entry["flip_v"]) != bool(run_summary["flip_v"]):
            errors.append("%s flip_v differs from run summary" % stem)

    evidence = {
        "schema_version": 1,
        "card": CARD,
        "plan": file_ref(PLAN_REL),
        "source_manifest": file_ref(SOURCE_MANIFEST_REL),
        "source_map": plan["source_map"],
        "exporter": plan["exporter"],
        "input_hashes": plan["input_hashes"],
        "runs": runs,
        "deterministic": deterministic,
        "conversion_dir": plan["policy"]["conversion_output_dir"],
        "models": model_evidence,
        "errors": errors,
        "ok": bool(deterministic and not errors),
    }
    write_json(CONVERT_EVIDENCE_REL, evidence)
    if not evidence["ok"]:
        print("CONVERT: FAILED errors=%d %s" % (len(errors), "; ".join(errors[:5])))
        return 2
    total_v = sum(m["vertices"] for m in model_evidence)
    total_t = sum(m["triangles"] for m in model_evidence)
    print("CONVERT: OK models=%d deterministic run1==run2 vertices=%d triangles=%d" % (len(model_evidence), total_v, total_t))
    return 0


# ------------------------------------------------------------------- import ---

def all_placeholder_bindings(bindings) -> bool:
    for binding in bindings:
        if binding is None:
            continue
        base = Path(str(binding).split(".")[0]).name
        if norm_token(base) not in PLACEHOLDER_MATERIAL_TOKENS:
            return False
    return True


def cmd_import() -> int:
    plan = plan_context()
    verify_inputs(plan)
    conversion = verify_conversion(plan)
    plan_ue = plan["ue_import"]
    target_rel = plan_ue["content_dir"]
    target_dir = ROOT / target_rel
    if target_dir.exists():
        existing = sorted(p for p in target_dir.rglob("*") if p.is_file())
        if existing:
            raise GateError("refusing to import: target content dir is not empty (%d files under %s)" % (len(existing), target_rel))
    expected_names = list(plan_ue["expected_package_names"])
    expected_packages = list(plan_ue["expected_packages"])
    package_for = dict(zip(expected_names, expected_packages))
    model_by_stem = {m["stem"]: m for m in conversion["models"]}
    outputs = []
    for stem in expected_names:
        m = model_by_stem.get(stem)
        if m is None:
            raise GateError("conversion evidence missing %s" % stem)
        outputs.append({"stem": stem, "gltf_path": m["gltf"], "gltf_sha256": m["sha256"]})
    spec_rel = IMPORT_DIR_REL + "/run-spec.json"
    spec = {
        "schema_version": 1,
        "card": CARD,
        "job": {"ue_target_path": plan_ue["ue_target_path"]},
        "outputs": outputs,
    }
    write_json(spec_rel, spec)
    result = core.run_ue_script(
        UE_IMPORT_SCRIPT_REL,
        IMPORT_DIR_REL + "/ue.log",
        IMPORT_DIR_REL + "/ue.stdout.txt",
        IMPORT_DIR_REL + "/ue.stderr.txt",
        timeout=900,
    )
    out_rel = IMPORT_DIR_REL + "/import-output.json"
    errors: list = []
    if result["exit_code"] != 0:
        errors.append("UE import commandlet exit code %d" % result["exit_code"])
    log_path = ROOT / result["log"]
    log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else ""
    marker_ok = ("P2_UE_SCENE_IMPORT_RUN: OK assets=%d" % len(expected_names)) in log_text
    if not marker_ok:
        errors.append("missing UE import marker P2_UE_SCENE_IMPORT_RUN: OK assets=%d" % len(expected_names))
    out = read_json(out_rel) if (ROOT / out_rel).is_file() else None
    if not isinstance(out, dict):
        errors.append("missing import-output.json")
    packages_evidence = []
    targets = []
    uasset_refs = []
    packages = []
    counts = {"static_mesh": 0, "material": 0, "texture": 0, "total_packages": 0}
    sources = []
    if isinstance(out, dict):
        if out.get("status") != "ok":
            errors.append("import-output status is not ok: %r (%s)" % (out.get("status"), out.get("error")))
        if out.get("engine_version") != core.EXPECTED_ENGINE_VERSION:
            errors.append("engine_version mismatch: %r" % out.get("engine_version"))
        for flag in ("import_materials", "import_textures", "import_animations", "import_skeletal_meshes", "replace_existing"):
            if out.get(flag) is not False:
                errors.append("import flag %s must be false, got %r" % (flag, out.get(flag)))
        if out.get("ue_target_path") != plan_ue["ue_target_path"]:
            errors.append("ue_target_path mismatch: %r" % out.get("ue_target_path"))
        assets = out.get("assets") or []
        if int(out.get("asset_count", -1)) != len(expected_names) or len(assets) != len(expected_names):
            errors.append("import asset count %r != expected %d" % (out.get("asset_count"), len(expected_names)))
        by_name = {}
        for item in assets:
            by_name[str(item.get("asset_name"))] = item
            cls = str(item.get("asset_class"))
            counts["total_packages"] += 1
            if cls == "StaticMesh":
                counts["static_mesh"] += 1
            elif cls == "Material" or cls == "MaterialInstanceConstant" or cls == "MaterialInterface":
                counts["material"] += 1
            elif cls == "Texture2D" or cls == "Texture":
                counts["texture"] += 1
            pkg = str(item.get("package", ""))
            if pkg != package_for.get(str(item.get("asset_name"))) and pkg.split(".")[0] != package_for.get(str(item.get("asset_name"))):
                errors.append("package name unexpected: %s" % pkg)
            if str(item.get("object_path")) != pkg.split(".")[0] + "." + str(item.get("asset_name")):
                errors.append("object_path unexpected: %s" % item.get("object_path"))
            bindings = list(item.get("material_slot_bindings") or [])
            if not all_placeholder_bindings(bindings):
                errors.append("%s has non-placeholder material binding: %r" % (item.get("asset_name"), bindings))
            packages_evidence.append({
                "package": str(item.get("package")),
                "asset_name": str(item.get("asset_name")),
                "asset_class": cls,
                "object_path": str(item.get("object_path")),
                "material_slots": int(item.get("material_slots", 0)),
                "material_slot_names": list(item.get("material_slot_names") or []),
                "material_slot_bindings": bindings,
            })
        if sorted(by_name) != sorted(expected_names):
            errors.append("asset names %r != expected %r" % (sorted(by_name), sorted(expected_names)))
        for stem in expected_names:
            item = by_name.get(stem)
            if item is None:
                continue
            if str(item.get("asset_class")) != "StaticMesh":
                errors.append("%s class %r != StaticMesh" % (stem, item.get("asset_class")))
            expect_slots = model_by_stem[stem]["material_names"]
            got_slots = [norm_token(n) for n in (item.get("material_slot_names") or [])]
            if got_slots != [norm_token(n) for n in expect_slots]:
                errors.append("%s slot names %r != expected %r" % (stem, item.get("material_slot_names"), expect_slots))
            if not all_placeholder_bindings(item.get("material_slot_bindings") or []):
                errors.append("%s slot bindings are not placeholder" % stem)
            targets.append({
                "stem": stem,
                "expected_package": package_for[stem],
                "expected_gltf": model_by_stem[stem]["gltf"],
                "expected_gltf_sha256": model_by_stem[stem]["sha256"],
                "imported_object_paths": [],
            })
        for item in out.get("sources") or []:
            sources.append({"stem": item.get("stem"), "gltf_path": repo_relative(item.get("gltf_path")), "gltf_sha256": item.get("gltf_sha256")})
        for item in out.get("imported_object_paths") or []:
            paths = [str(p) for p in item.get("imported_object_paths") or []]
            stem = str(item.get("stem"))
            norm_rel = repo_relative(item.get("gltf_path"))
            if norm_rel != next((o["gltf_path"] for o in outputs if o["stem"] == stem), None):
                errors.append("imported_object_paths gltf_path mismatch for %s: %r" % (stem, item.get("gltf_path")))
            if not paths:
                errors.append("imported_object_paths empty for %s" % stem)
            for p in paths:
                if not p.startswith(plan_ue["ue_target_path"].rstrip("/") + "/"):
                    errors.append("imported object path outside target root: %s" % p)
            for target in targets:
                if target["stem"] == stem:
                    target["imported_object_paths"] = paths
        if sources != [{"stem": o["stem"], "gltf_path": o["gltf_path"], "gltf_sha256": o["gltf_sha256"]} for o in outputs]:
            errors.append("import sources differ from requested outputs")

    # Content directory on disk: exactly the 8 expected uassets, nothing else.
    uasset_files = []
    if target_dir.is_dir():
        files = sorted(p for p in target_dir.rglob("*") if p.is_file())
        uasset_files = [p for p in files if p.suffix.lower() == ".uasset"]
        on_disk_names = sorted(p.relative_to(target_dir).with_suffix("").as_posix() for p in uasset_files)
        if on_disk_names != sorted(expected_names):
            errors.append("content dir uassets %r != expected %r" % (on_disk_names, sorted(expected_names)))
        others = [p.relative_to(target_dir).as_posix() for p in files if p.suffix.lower() != ".uasset"]
        if others:
            errors.append("unexpected non-uasset files in target content dir: %r" % others[:10])
        for p in uasset_files:
            rel = p.relative_to(ROOT).as_posix()
            ref = file_ref(rel)
            uasset_refs.append(ref)
    else:
        errors.append("target content dir missing after import: %s" % target_rel)

    evidence = {
        "schema_version": 1,
        "card": CARD,
        "ok": bool(not errors),
        "plan": file_ref(PLAN_REL),
        "conversion_evidence": file_ref(CONVERT_EVIDENCE_REL),
        "run_spec": file_ref(spec_rel),
        "run_ue": result,
        "run_output": file_ref(out_rel) if (ROOT / out_rel).is_file() else None,
        "marker_ok": marker_ok,
        "engine_version": out.get("engine_version") if isinstance(out, dict) else None,
        "flags": {
            "import_materials": out.get("import_materials") if isinstance(out, dict) else None,
            "import_textures": out.get("import_textures") if isinstance(out, dict) else None,
            "import_animations": out.get("import_animations") if isinstance(out, dict) else None,
            "import_skeletal_meshes": out.get("import_skeletal_meshes") if isinstance(out, dict) else None,
            "replace_existing": out.get("replace_existing") if isinstance(out, dict) else None,
        },
        "ue_target_path": plan_ue["ue_target_path"],
        "content_dir": target_rel,
        "sources": sources,
        "packages": packages_evidence,
        "targets": targets,
        "uassets": uasset_refs,
        "counts": counts,
        "errors": errors,
    }
    write_json(IMPORT_EVIDENCE_REL, evidence)
    if not evidence["ok"]:
        print("IMPORT: FAILED errors=%d %s" % (len(errors), "; ".join(errors[:6])))
        return 2
    print("IMPORT: OK packages=%d static_mesh=%d material=%d texture=%d" % (
        counts["total_packages"], counts["static_mesh"], counts["material"], counts["texture"]))
    return 0


# ----------------------------------------------------------------- readback ---

def verify_import(plan) -> dict:
    if not (ROOT / IMPORT_EVIDENCE_REL).is_file():
        raise GateError("missing import evidence; run --import first")
    evidence = read_json(IMPORT_EVIDENCE_REL)
    if evidence.get("ok") is not True:
        raise GateError("import evidence is not ok")
    if evidence.get("plan", {}).get("sha256") != core.sha256_file(ROOT / PLAN_REL):
        raise GateError("import evidence was produced against another plan")
    if evidence.get("conversion_evidence", {}).get("sha256") != core.sha256_file(ROOT / CONVERT_EVIDENCE_REL):
        raise GateError("import evidence does not match conversion evidence")
    for ref in evidence.get("uassets", []):
        path = ROOT / ref["path"]
        if not path.is_file() or core.sha256_file(path) != ref["sha256"]:
            raise GateError("imported uasset changed since import evidence: %s" % ref["path"])
    return evidence


def build_readback_input(plan) -> dict:
    names = list(plan["ue_import"]["expected_package_names"])
    packages = list(plan["ue_import"]["expected_packages"])
    rb_models = []
    for name, package in zip(names, packages):
        model = next(m for m in plan["models"] if m["stem"] == name)
        arrays = model_arrays(ROOT / model["gltf"])
        rb_models.append({
            "stem": name,
            "package_name": package,
            "object_path": package + "." + name,
            "expects": {
                "positions": arrays["positions"],
                "uvs": arrays["uvs"],
                "triangles": arrays["triangles"],
                "slot_names": arrays["slot_names"],
            },
        })
    return {
        "schema_version": 1,
        "card": CARD,
        "job_id": "p2_scene_sample_readback",
        "ue_target_path": plan["ue_import"]["ue_target_path"],
        "tolerance": plan["readback"]["tolerance"],
        "expected_packages": [{"package_name": n, "unit": "static_mesh"} for n in names],
        "models": rb_models,
    }


def cmd_readback() -> int:
    plan = plan_context()
    verify_inputs(plan)
    verify_import(plan)
    spec_rel = plan["readback"]["input"]
    spec = build_readback_input(plan)
    write_json(spec_rel, spec)
    result = core.run_ue_script(
        UE_READBACK_SCRIPT_REL,
        READBACK_DIR_REL + "/ue.log",
        READBACK_DIR_REL + "/ue.stdout.txt",
        READBACK_DIR_REL + "/ue.stderr.txt",
        timeout=900,
    )
    out_rel = plan["readback"]["output"]
    errors: list = []
    if result["exit_code"] != 0:
        errors.append("UE readback commandlet exit code %d" % result["exit_code"])
    log_path = ROOT / result["log"]
    log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else ""
    marker = "P2_SCENE_READBACK: DONE meshes=%d readback_ok=%d" % (len(plan["models"]), len(plan["models"]))
    if marker not in log_text:
        errors.append("missing UE readback marker: %s" % marker)
    out = read_json(out_rel) if (ROOT / out_rel).is_file() else None
    meshes = []
    if not isinstance(out, dict):
        errors.append("missing readback-output.json")
    else:
        if out.get("ok") is not True:
            errors.append("readback-output ok is not true")
        if out.get("read_only") is not True or out.get("import_api_called") is not False or out.get("save_api_called") is not False:
            errors.append("readback flags are not read-only")
        if out.get("engine_version") != core.EXPECTED_ENGINE_VERSION:
            errors.append("readback engine_version mismatch: %r" % out.get("engine_version"))
        expected_names = list(plan["ue_import"]["expected_package_names"])
        scanned_raw = list(out.get("packages_scanned") or [])
        scanned = sorted(Path(str(p)).name for p in scanned_raw)
        if scanned != sorted(expected_names):
            errors.append("registry packages_scanned %r != expected %r" % (scanned, sorted(expected_names)))
        by_stem = {m["stem"]: m for m in out.get("meshes") or []}
        if sorted(by_stem) != sorted(expected_names):
            errors.append("readback meshes %r != expected %r" % (sorted(by_stem), sorted(expected_names)))
        for stem in expected_names:
            m = by_stem.get(stem)
            if m is None:
                continue
            meshes.append({
                "stem": stem,
                "package_name": m.get("package_name"),
                "object_path": m.get("object_path"),
                "class_name": m.get("class_name"),
                "vertex_count": m.get("vertex_count"),
                "triangle_count": m.get("triangle_count"),
                "vertex_instance_count": m.get("vertex_instance_count"),
                "position_bad": m.get("position_bad"),
                "position_max_err_cm": m.get("position_max_err_cm"),
                "triangle_bad": m.get("triangle_bad"),
                "winding_bad": m.get("winding_bad"),
                "uv_corner_count": m.get("uv_corner_count"),
                "uv_bad": m.get("uv_bad"),
                "uv_max_err": m.get("uv_max_err"),
                "uv_channels": m.get("uv_channels"),
                "uv_channels_note": m.get("uv_channels_note"),
                "material_slot_count": m.get("material_slot_count"),
                "material_slot_names": m.get("material_slot_names"),
                "material_slot_bindings": m.get("material_slot_bindings"),
                "slot_names_match": m.get("slot_names_match"),
                "placeholder_bindings": m.get("placeholder_bindings"),
                "all_placeholder_bindings": m.get("all_placeholder_bindings"),
                "bounds_origin": m.get("bounds_origin"),
                "bounds_extent": m.get("bounds_extent"),
                "expected_bounds_origin": m.get("expected_bounds_origin"),
                "expected_bounds_extent": m.get("expected_bounds_extent"),
                "bounds_max_err_cm": m.get("bounds_max_err_cm"),
                "bounds_tolerance_cm": m.get("bounds_tolerance_cm"),
                "bounds_bad": m.get("bounds_bad"),
                "mesh_bounds_ok": m.get("mesh_bounds_ok"),
                "errors": m.get("errors") or [],
                "ok": bool(m.get("mesh_bounds_ok")) and not (m.get("errors") or []),
            })
            if m.get("errors"):
                errors.append("%s readback errors: %s" % (stem, m.get("errors")))
            if m.get("class_name") != "StaticMesh":
                errors.append("%s readback class %r != StaticMesh" % (stem, m.get("class_name")))
            if m.get("mesh_bounds_ok") is not True:
                errors.append("%s mesh_bounds_ok is not true" % stem)
            if m.get("position_bad") != 0:
                errors.append("%s position_bad=%r" % (stem, m.get("position_bad")))
            if m.get("triangle_bad") != 0 or m.get("winding_bad") != 0:
                errors.append("%s triangle_bad=%r winding_bad=%r" % (stem, m.get("triangle_bad"), m.get("winding_bad")))
            if m.get("uv_bad") != 0:
                errors.append("%s uv_bad=%r" % (stem, m.get("uv_bad")))
            if m.get("slot_names_match") is not True:
                errors.append("%s slot_names_match is not true" % stem)
            if m.get("all_placeholder_bindings") is not True:
                errors.append("%s has non-placeholder bindings" % stem)
            if m.get("bounds_bad") != 0:
                errors.append("%s bounds_bad=%r" % (stem, m.get("bounds_bad")))
            if m.get("uv_channels") is not None and int(m.get("uv_channels")) < int(plan["readback"]["expected_uv_channels"]):
                errors.append("%s uv_channels=%r < expected" % (stem, m.get("uv_channels")))
        if int(out.get("readback_ok_count", -1)) != len(plan["models"]):
            errors.append("readback_ok_count %r != %d" % (out.get("readback_ok_count"), len(plan["models"])))
        if out.get("errors"):
            errors.append("readback errors: %s" % out.get("errors"))

    evidence = {
        "schema_version": 1,
        "card": CARD,
        "ok": bool(not errors),
        "plan": file_ref(PLAN_REL),
        "import_evidence": file_ref(IMPORT_EVIDENCE_REL),
        "input": file_ref(spec_rel),
        "output": file_ref(out_rel) if (ROOT / out_rel).is_file() else None,
        "run_ue": result,
        "marker_ok": marker in log_text,
        "readback_ok_count": out.get("readback_ok_count") if isinstance(out, dict) else None,
        "read_only": out.get("read_only") if isinstance(out, dict) else None,
        "import_api_called": out.get("import_api_called") if isinstance(out, dict) else None,
        "save_api_called": out.get("save_api_called") if isinstance(out, dict) else None,
        "packages_scanned": scanned_raw if isinstance(out, dict) else None,
        "meshes": meshes,
        "errors": errors,
    }
    write_json(READBACK_EVIDENCE_REL, evidence)
    if not evidence["ok"]:
        print("READBACK: FAILED errors=%d %s" % (len(errors), "; ".join(errors[:6])))
        return 2
    print("READBACK: OK meshes=%d readback_ok=%d" % (len(meshes), evidence["readback_ok_count"]))
    return 0


# ---------------------------------------------------------------------- map ---

def angle_diff_deg(a: float, b: float) -> float:
    d = (a - b) % 360.0
    if d > 180.0:
        d -= 360.0
    return abs(d)


def cmd_map() -> int:
    plan = plan_context()
    verify_inputs(plan)
    import_evidence = verify_import(plan)
    plan_map = plan["map"]
    umap_rel = plan_map["file"]
    umap_path = ROOT / umap_rel
    if umap_path.exists():
        raise GateError("refusing to overwrite existing staging map: %s" % umap_rel)
    names = list(plan["ue_import"]["expected_package_names"])
    packages = list(plan["ue_import"]["expected_packages"])
    package_for = dict(zip(names, packages))
    actors = []
    for pl in plan["placements"]:
        stem = pl["model"]
        if stem not in package_for:
            raise GateError("placement model not in import set: %s" % stem)
        actors.append({
            "label": pl["label"],
            "stem": stem,
            "mesh": package_for[stem] + "." + stem,
            "location_cm": pl["location"],
            "rotation": pl["rotation"],
            "scale": pl["scale"],
            "cast_shadow": bool(pl["cast_shadow"]),
        })
    if len(actors) != int(plan_map["static_mesh_actor_count"]):
        raise GateError("placement count %d != plan static_mesh_actor_count %r" % (len(actors), plan_map["static_mesh_actor_count"]))
    spec_rel = plan_map["run_spec"]
    spec = {
        "schema_version": 1,
        "card": CARD,
        "package_path": plan_map["package_path"],
        "umap_rel": umap_rel,
        "actors": actors,
        "diagnostic_camera": {
            "label": plan_map["diagnostic_camera"]["label"],
            "location": plan_map["diagnostic_camera"]["location"],
            "rotation": plan_map["diagnostic_camera"]["rotation"],
        },
        "lights": plan_map["lights"],
        "placeholder_asset_roots": plan_map["placeholder_asset_roots"],
    }
    write_json(spec_rel, spec)
    result = core.run_ue_script(
        UE_MAP_SCRIPT_REL,
        MAP_DIR_REL + "/ue.log",
        MAP_DIR_REL + "/ue.stdout.txt",
        MAP_DIR_REL + "/ue.stderr.txt",
        timeout=900,
    )
    out_rel = plan_map["run_output"]
    errors: list = []
    if result["exit_code"] != 0:
        errors.append("UE map commandlet exit code %d" % result["exit_code"])
    log_path = ROOT / result["log"]
    log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else ""
    marker = "P2_SCENE_UE_MAP: DONE actors=%d static_mesh=%d" % (len(plan["placements"]) + 1 + len(plan_map["lights"]), len(plan["placements"]))
    if marker not in log_text:
        errors.append("missing UE map marker: %s" % marker)
    out = read_json(out_rel) if (ROOT / out_rel).is_file() else None
    placements_ok = 0
    actors_evidence = []
    if not isinstance(out, dict):
        errors.append("missing map-output.json")
    else:
        if out.get("ok") is not True:
            errors.append("map-output ok is not true: %s" % (out.get("errors") or []))
        if out.get("created_level") is not True or out.get("saved") is not True:
            errors.append("map created_level/saved not true")
        if out.get("package_path") != plan_map["package_path"]:
            errors.append("map package_path mismatch: %r" % out.get("package_path"))
        if out.get("umap_rel") != umap_rel:
            errors.append("map umap_rel mismatch: %r" % out.get("umap_rel"))
        if out.get("engine_version") != core.EXPECTED_ENGINE_VERSION:
            errors.append("map engine_version mismatch: %r" % out.get("engine_version"))
        if int(out.get("static_mesh_actor_count", -1)) != len(plan["placements"]):
            errors.append("static_mesh_actor_count %r != %d" % (out.get("static_mesh_actor_count"), len(plan["placements"])))
        if out.get("placeholder_refs"):
            errors.append("placeholder refs present: %s" % out.get("placeholder_refs"))
        by_label = {}
        for item in out.get("actors") or []:
            by_label[str(item.get("label"))] = item
        for pl in plan["placements"]:
            found = by_label.get(pl["label"])
            if found is None:
                errors.append("placement missing in map: %s" % pl["label"])
                continue
            if found.get("class") != "StaticMeshActor":
                errors.append("%s class %r != StaticMeshActor" % (pl["label"], found.get("class")))
            expected_mesh = package_for[pl["model"]] + "." + pl["model"]
            if str(found.get("mesh")) != expected_mesh and str(found.get("mesh")).split(".")[0] != expected_mesh.split(".")[0]:
                errors.append("%s mesh %r != %r" % (pl["label"], found.get("mesh"), expected_mesh))
            loc = found.get("location") or [0, 0, 0]
            rot = found.get("rotation") or [0, 0, 0]
            scale = found.get("scale") or [0, 0, 0]
            loc_err = max(abs(float(loc[i]) - float(pl["location"][i])) for i in range(3))
            rot_err = max(
                abs(float(rot[0]) - float(pl["rotation"][1])),
                angle_diff_deg(float(rot[1]), float(pl["rotation"][2])),
                angle_diff_deg(float(rot[2]), float(pl["rotation"][0])),
            )
            scale_err = max(abs(float(scale[i]) - float(pl["scale"][i])) for i in range(3))
            placement_ok = (loc_err <= 0.01 and rot_err <= 0.01 and scale_err <= 0.001 and bool(found.get("cast_shadow")) == bool(pl["cast_shadow"]))
            if placement_ok:
                placements_ok += 1
            else:
                errors.append("placement mismatch %s loc=%.4f rot=%.4f scale=%.4f" % (pl["label"], loc_err, rot_err, scale_err))
            actors_evidence.append({
                "label": pl["label"],
                "stem": pl["model"],
                "class": found.get("class"),
                "mesh": found.get("mesh"),
                "location": loc,
                "rotation_pitch_yaw_roll": rot,
                "scale": scale,
                "cast_shadow": bool(found.get("cast_shadow")),
                "location_err_cm": round(loc_err, 5),
                "rotation_err_deg": round(rot_err, 5),
                "scale_err": round(scale_err, 6),
                "ok": bool(placement_ok),
            })
        cam_in = plan_map["diagnostic_camera"]
        cam_out = out.get("diagnostic_camera") or {}
        cam_loc_err = max(abs(float(cam_out.get("location", [0, 0, 0])[i]) - float(cam_in["location"][i])) for i in range(3)) if cam_out else 999
        cam_rot_out = cam_out.get("rotation") or [0, 0, 0]
        cam_rot_err = max(abs(float(cam_rot_out[i]) - float(cam_in["rotation"][i])) for i in range(3)) if cam_out else 999
        if cam_out.get("label") != cam_in["label"] or cam_out.get("class") != "CameraActor":
            errors.append("diagnostic camera label/class mismatch: %r" % cam_out.get("label"))
        if cam_out.get("diagnostic_only") is not True or cam_out.get("original_camera_or_fov_claim") is not False:
            errors.append("diagnostic camera flags are not diagnostic-only")
        if cam_loc_err > 0.01 or cam_rot_err > 0.01:
            errors.append("diagnostic camera transform mismatch loc=%.4f rot=%.4f" % (cam_loc_err, cam_rot_err))
        expected_lights = plan_map["lights"]
        got_lights = out.get("lights") or []
        if len(got_lights) != len(expected_lights):
            errors.append("lights count %d != %d" % (len(got_lights), len(expected_lights)))
        for want, got in zip(expected_lights, got_lights):
            want_class = "DirectionalLight" if want["kind"] == "directional" else "SkyLight"
            if got.get("label") != want["label"] or got.get("class") != want_class:
                errors.append("light mismatch: %r vs %r" % (got, want))

    umap_ref = file_ref(umap_rel) if umap_path.is_file() else None
    if umap_ref is None:
        errors.append("staging map file missing: %s" % umap_rel)
    evidence = {
        "schema_version": 1,
        "card": CARD,
        "ok": bool(not errors),
        "plan": file_ref(PLAN_REL),
        "import_evidence": file_ref(IMPORT_EVIDENCE_REL),
        "run_spec": file_ref(spec_rel),
        "run_ue": result,
        "run_output": file_ref(out_rel) if (ROOT / out_rel).is_file() else None,
        "marker_ok": marker in log_text,
        "package_path": plan_map["package_path"],
        "umap": umap_ref,
        "static_mesh_actor_count": len(plan["placements"]),
        "placements_ok": placements_ok,
        "actors": actors_evidence,
        "diagnostic_camera": out.get("diagnostic_camera") if isinstance(out, dict) else None,
        "lights": out.get("lights") if isinstance(out, dict) else None,
        "placeholder_refs": out.get("placeholder_refs") if isinstance(out, dict) else None,
        "errors": errors,
    }
    write_json(MAP_EVIDENCE_REL, evidence)
    if not evidence["ok"]:
        print("MAP: FAILED errors=%d %s" % (len(errors), "; ".join(errors[:6])))
        return 2
    print("MAP: OK actors=%d static_mesh=%d placements_ok=%d umap=%s" % (
        len(plan["placements"]) + 1 + len(plan_map["lights"]), len(plan["placements"]), placements_ok, umap_ref["sha256"][:16]))
    return 0


# ---------------------------------------------------------------- ledger/audit --

def _is_sha(text) -> bool:
    return isinstance(text, str) and len(text) == 64 and all(c in "0123456789abcdef" for c in text)


def _ref_ok(ref, ctx, errors, label):
    if not isinstance(ref, dict):
        errors.append("%s: reference is not an object" % label)
        return
    if not _is_sha(ref.get("sha256")):
        errors.append("%s: sha256 malformed" % label)
    if not isinstance(ref.get("byte_size"), int) or ref.get("byte_size", 0) <= 0:
        errors.append("%s: byte_size invalid" % label)
    if ctx.file_sha(ref.get("path")) != ref.get("sha256"):
        errors.append("%s: disk sha mismatch for %s" % (label, ref.get("path")))
    if ctx.file_size(ref.get("path")) != ref.get("byte_size"):
        errors.append("%s: disk byte_size mismatch for %s" % (label, ref.get("path")))


def _baseline_file(item, ctx):
    path = item["path"]
    exp_sha = item["sha256"]
    exp_size = int(item["byte_size"])
    act_sha = ctx.file_sha(path)
    act_size = ctx.file_size(path)
    return {
        "path": path,
        "sha256": act_sha or "0" * 64,
        "byte_size": act_size if isinstance(act_size, int) and act_size > 0 else 1,
        "expected_sha256": exp_sha,
        "expected_byte_size": exp_size,
        "unchanged": bool(act_sha == exp_sha and act_size == exp_size),
    }


def _baseline_group(items, ctx):
    files = [_baseline_file(item, ctx) for item in items]
    return {"files": files, "all_unchanged": all(f["unchanged"] for f in files)}


def _tool_ref(rel):
    return {"path": rel, "sha256": core.sha256_file(ROOT / rel)}


def _source_file_sha(source_root, rel):
    path = Path(str(source_root)) / str(rel)
    return core.sha256_file(path) if path.is_file() else None


def _source_file_size(source_root, rel):
    path = Path(str(source_root)) / str(rel)
    return path.stat().st_size if path.is_file() else None


def _run_ref(run):
    return {
        "command": run.get("command"),
        "exit_code": run.get("exit_code"),
        "seconds": run.get("seconds"),
        "log": run.get("log"),
        "stdout": run.get("stdout"),
        "stderr": run.get("stderr"),
    }


def _ledger_policy(plan):
    return {key: plan["policy"][key] for key in LEDGER_POLICY_KEYS}


def cmd_assemble() -> int:
    plan = plan_context()
    verify_inputs(plan)
    convert = verify_conversion(plan)
    import_evidence = verify_import(plan)
    readback = read_json(READBACK_EVIDENCE_REL)
    map_ev = read_json(MAP_EVIDENCE_REL)
    if readback.get("ok") is not True:
        raise GateError("readback evidence is not ok")
    if map_ev.get("ok") is not True:
        raise GateError("map evidence is not ok")
    ctx = core.DiskContext()
    source_manifest = read_json(SOURCE_MANIFEST_REL)
    source_root = str(source_manifest.get("source_root", ""))
    source_map = plan["source_map"]

    input_files = []
    for name, ref in plan["input_hashes"].items():
        if name == "103.map":
            continue
        input_files.append({
            "name": name,
            "path": ref["path"],
            "sha256": _source_file_sha(source_root, ref["path"]) or "0" * 64,
            "byte_size": _source_file_size(source_root, ref["path"]) or 1,
            "expected_sha256": ref["sha256"],
            "expected_byte_size": int(ref["byte_size"]),
        })
    inputs = {
        "source_root": source_root,
        "source_map": {
            "path": source_map["path"],
            "sha256": _source_file_sha(source_root, source_map["path"]) or "0" * 64,
            "byte_size": _source_file_size(source_root, source_map["path"]) or 1,
            "expected_sha256": source_map["sha256"],
            "expected_byte_size": int(source_map["byte_size"]),
        },
        "files": input_files,
    }

    runs = convert.get("runs") or []
    run_same = bool(len(runs) == 2 and runs[0].get("summaries") == runs[1].get("summaries"))
    conv_models = []
    for model in convert.get("models") or []:
        conv_models.append({
            "stem": model["stem"],
            "gltf": model["gltf"],
            "sha256": model["sha256"],
            "byte_size": int(model["byte_size"]),
            "vertices": int(model["vertices"]),
            "triangles": int(model["triangles"]),
            "primitive_count": int(model["primitive_count"]),
            "material_names": list(model["material_names"]),
            "material_count": int(model["material_count"]),
            "flip_v": bool(model["flip_v"]),
            "bounds_min_m": list(model["bounds_min_m"]),
            "bounds_max_m": list(model["bounds_max_m"]),
        })
    plan_models = {m["stem"]: m for m in plan["models"]}
    stats_match = len(conv_models) == len(plan["models"])
    for entry in conv_models:
        want = plan_models.get(entry["stem"])
        if want is None:
            stats_match = False
            continue
        for key in ("vertices", "triangles", "primitive_count", "material_names", "material_count"):
            if entry[key] != want[key]:
                stats_match = False
        if bool(entry["flip_v"]) != bool(want["flip_v"]):
            stats_match = False
    conversion = {
        "evidence": file_ref(CONVERT_EVIDENCE_REL),
        "deterministic": bool(convert.get("deterministic")),
        "independent_runs": len(runs),
        "run1_run2_byte_identical": run_same,
        "conversion_dir": plan["policy"]["conversion_output_dir"],
        "stats_match_expected": bool(stats_match),
        "models": conv_models,
    }

    imp_out_rel = plan["ue_import"]["run_output"]
    imp_out = read_json(imp_out_rel)
    uasset_by_path = {u["path"]: u for u in import_evidence.get("uassets") or []}
    content_dir = plan["ue_import"]["content_dir"]
    packages = []
    for pkg in import_evidence.get("packages") or []:
        uasset_path = "%s/%s.uasset" % (content_dir, pkg["asset_name"])
        uasset = uasset_by_path.get(uasset_path)
        if uasset is None:
            raise GateError("import evidence missing uasset ref for %s" % pkg["asset_name"])
        packages.append({
            "package": pkg["package"],
            "asset_name": pkg["asset_name"],
            "asset_class": pkg["asset_class"],
            "object_path": pkg["object_path"],
            "uasset": {"path": uasset["path"], "sha256": uasset["sha256"], "byte_size": int(uasset["byte_size"])},
        })
    flags = import_evidence.get("flags") or {}
    import_ledger = {
        "evidence": file_ref(IMPORT_EVIDENCE_REL),
        "run": _run_ref(import_evidence["run_ue"]),
        "run_spec": import_evidence["run_spec"],
        "run_output": import_evidence["run_output"],
        "engine_version": import_evidence["engine_version"],
        "importer_class": imp_out["importer_class"],
        "pipeline_override_class": imp_out["pipeline_override_class"],
        "headless": True,
        "visible_window": False,
        "launcher": Path(core.LAUNCHER).name,
        "commandlet": "pythonscript",
        "ue_target_path": import_evidence["ue_target_path"],
        "content_dir": import_evidence["content_dir"],
        "target_dir_empty_before": True,
        "import_materials": bool(flags.get("import_materials")),
        "import_textures": bool(flags.get("import_textures")),
        "import_animations": bool(flags.get("import_animations")),
        "import_skeletal_meshes": bool(flags.get("import_skeletal_meshes")),
        "replace_existing": bool(flags.get("replace_existing")),
        "asset_count": int(imp_out["asset_count"]),
        "max_generated_asset_packages": int(plan["ue_import"]["expected_counts"]["max_generated_asset_packages"]),
        "counts": import_evidence["counts"],
        "sources": import_evidence["sources"],
        "packages": packages,
    }

    rb_out = read_json(plan["readback"]["output"])
    rb_fields = (
        "stem", "package_name", "object_path", "class_name", "vertex_count", "triangle_count",
        "vertex_instance_count", "position_bad", "position_max_err_cm", "triangle_bad", "winding_bad",
        "uv_corner_count", "uv_bad", "uv_max_err", "uv_channels", "uv_channels_note",
        "material_slot_count", "slot_names_match", "placeholder_bindings", "all_placeholder_bindings",
        "bounds_bad", "bounds_max_err_cm", "bounds_tolerance_cm", "mesh_bounds_ok", "errors", "ok",
    )
    readback_ledger = {
        "evidence": file_ref(READBACK_EVIDENCE_REL),
        "run": _run_ref(readback["run_ue"]),
        "input": readback["input"],
        "output": readback["output"],
        "engine_version": rb_out["engine_version"],
        "ue_target_path": rb_out["ue_target_path"],
        "read_only": bool(readback["read_only"]),
        "import_api_called": bool(readback["import_api_called"]),
        "save_api_called": bool(readback["save_api_called"]),
        "expected_mesh_readback": int(plan["readback"]["expected_mesh_readback"]),
        "readback_ok_count": int(readback["readback_ok_count"]),
        "packages_scanned": list(readback["packages_scanned"]),
        "tolerance": dict(plan["readback"]["tolerance"]),
        "meshes": [{k: m.get(k) for k in rb_fields} for m in readback.get("meshes") or []],
    }

    map_out = read_json(plan["map"]["run_output"])
    cam = map_ev.get("diagnostic_camera") or {}
    map_ledger = {
        "evidence": file_ref(MAP_EVIDENCE_REL),
        "run": _run_ref(map_ev["run_ue"]),
        "run_spec": map_ev["run_spec"],
        "run_output": map_ev["run_output"],
        "engine_version": map_out["engine_version"],
        "package_path": map_ev["package_path"],
        "umap_rel": map_out["umap_rel"],
        "umap": map_ev["umap"],
        "created_level": bool(map_out["created_level"]),
        "saved": bool(map_out["saved"]),
        "static_mesh_actor_count": int(map_ev["static_mesh_actor_count"]),
        "placements_ok": int(map_ev["placements_ok"]),
        "actors": list(map_ev.get("actors") or []),
        "diagnostic_camera": {
            "label": cam.get("label"),
            "class": cam.get("class"),
            "location": list(cam.get("location") or []),
            "rotation": list(cam.get("rotation") or []),
            "diagnostic_only": bool(cam.get("diagnostic_only")),
            "original_camera_or_fov_claim": bool(cam.get("original_camera_or_fov_claim")),
        },
        "lights": list(map_ev.get("lights") or []),
        "placeholder_refs": list(map_ev.get("placeholder_refs") or []),
    }

    ledger = {
        "schema_version": 1,
        "ledger_id": "p2-scene-sample-ledger-v1",
        "card": CARD,
        "phase": PHASE,
        "scope": plan["scope"],
        "sample_id": "p2_scene_sample_103_props_36",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "verdict": "pass",
        "staging_only": True,
        "formal_import_admitted": False,
        "runtime_claims": 0,
        "placeholder_refs": 0,
        "plan": file_ref(PLAN_REL),
        "source_manifest": file_ref(SOURCE_MANIFEST_REL),
        "exporter": {rel: ctx.file_sha(rel) or "0" * 64 for rel in plan["exporter"]},
        "policy": _ledger_policy(plan),
        "tools": {
            "p2_scene": _tool_ref("Tools/original_import/p2_scene.py"),
            "ue_import": _tool_ref(UE_IMPORT_SCRIPT_REL),
            "ue_readback": _tool_ref(UE_READBACK_SCRIPT_REL),
            "ue_map": _tool_ref(UE_MAP_SCRIPT_REL),
        },
        "engine": {
            "version": core.EXPECTED_ENGINE_VERSION,
            "launcher": Path(core.LAUNCHER).name,
            "launcher_path": core.LAUNCHER,
            "commandlet": "pythonscript",
            "headless": True,
            "visible_window": False,
        },
        "inputs": inputs,
        "conversion": conversion,
        "import": import_ledger,
        "readback": readback_ledger,
        "map": map_ledger,
        "baselines": {
            "p1_immutable": _baseline_group(plan["policy"]["p1_immutable_packages"], ctx),
            "p2_01_immutable": _baseline_group(plan["policy"]["p2_character_immutable_packages"], ctx),
            "p2_01_map": _baseline_file(plan["policy"]["p2_character_map_immutable"], ctx),
        },
        "holdouts": [
            {"id": h["id"], "status": "holdout", "detail": h["detail"]}
            for h in plan["holdouts"]
        ],
        "evidence_paths": [CONVERT_EVIDENCE_REL, IMPORT_EVIDENCE_REL, READBACK_EVIDENCE_REL, MAP_EVIDENCE_REL],
    }
    errors = audit_ledger(ledger, ctx, plan)
    ledger["verdict"] = "pass" if not errors else "fail"
    write_json(LEDGER_REL, ledger)
    if errors:
        print("P2_SCENE ASSEMBLE: FAIL (%d audit errors): %s" % (len(errors), " | ".join(errors[:8])))
        return 2
    print("P2_SCENE ASSEMBLE: OK ledger=%s verdict=pass" % LEDGER_REL)
    return 0


def audit_ledger(ledger, ctx, plan=None) -> list:
    errors = []
    if plan is None:
        plan = read_json(PLAN_REL)
    schema = read_json(SCHEMA_REL)
    for item in core.validate_schema(ledger, schema, schema):
        errors.append("schema: " + item)
    plan_schema = read_json(PLAN_SCHEMA_REL)
    for item in core.validate_schema(plan, plan_schema, plan_schema):
        errors.append("plan schema: " + item)

    # identity / policy
    if ledger.get("card") != CARD or ledger.get("phase") != PHASE:
        errors.append("ledger card/phase mismatch")
    if ledger.get("ledger_id") != "p2-scene-sample-ledger-v1":
        errors.append("ledger_id mismatch")
    if ledger.get("sample_id") != "p2_scene_sample_103_props_36":
        errors.append("sample_id mismatch")
    if ledger.get("scope") != plan.get("scope"):
        errors.append("ledger scope differs from plan")
    if ledger.get("staging_only") is not True:
        errors.append("staging_only must be true")
    if ledger.get("formal_import_admitted") is not False:
        errors.append("formal_import_admitted must stay false")
    if ledger.get("runtime_claims") != 0:
        errors.append("runtime_claims must stay 0")
    if ledger.get("placeholder_refs") != 0:
        errors.append("placeholder_refs must stay 0")
    if ledger.get("verdict") != "pass":
        errors.append("ledger verdict is not pass")
    ledger_policy = ledger.get("policy") or {}
    for key in LEDGER_POLICY_KEYS:
        if ledger_policy.get(key) != plan["policy"].get(key):
            errors.append("ledger policy differs from plan at %r" % key)

    # plan / manifest / exporter pins
    _ref_ok(ledger.get("plan"), ctx, errors, "plan")
    if ledger.get("plan", {}).get("path") != PLAN_REL:
        errors.append("ledger plan path differs from PLAN_REL")
    _ref_ok(ledger.get("source_manifest"), ctx, errors, "source_manifest")
    if ledger.get("source_manifest", {}).get("path") != SOURCE_MANIFEST_REL:
        errors.append("ledger source_manifest path differs")
    exporter = ledger.get("exporter") or {}
    for rel, sha in plan["exporter"].items():
        if exporter.get(rel) != sha:
            errors.append("ledger exporter sha mismatch for %s" % rel)
        if ctx.file_sha(rel) != sha:
            errors.append("disk exporter differs from plan pin: %s" % rel)
    if set(exporter) != set(plan["exporter"]):
        errors.append("ledger exporter key set differs from plan")

    # tools pinned by self-check
    tools_expected = {
        "p2_scene": "Tools/original_import/p2_scene.py",
        "ue_import": UE_IMPORT_SCRIPT_REL,
        "ue_readback": UE_READBACK_SCRIPT_REL,
        "ue_map": UE_MAP_SCRIPT_REL,
    }
    tools = ledger.get("tools") or {}
    for key, rel in tools_expected.items():
        tool = tools.get(key) or {}
        if tool.get("path") != rel:
            errors.append("ledger tools.%s path %r != %r" % (key, tool.get("path"), rel))
        if not _is_sha(tool.get("sha256")) or ctx.file_sha(rel) != tool.get("sha256"):
            errors.append("ledger tools.%s sha does not match disk tool" % key)

    # engine
    engine = ledger.get("engine") or {}
    if engine.get("version") != core.EXPECTED_ENGINE_VERSION:
        errors.append("engine version mismatch")
    if engine.get("launcher") != Path(core.LAUNCHER).name or engine.get("launcher_path") != core.LAUNCHER:
        errors.append("engine launcher mismatch")
    if engine.get("commandlet") != "pythonscript" or engine.get("headless") is not True or engine.get("visible_window") is not False:
        errors.append("engine commandlet/headless flags mismatch")

    # inputs
    inputs = ledger.get("inputs") or {}
    source_manifest = read_json(SOURCE_MANIFEST_REL)
    source_root = str(source_manifest.get("source_root", ""))
    if inputs.get("source_root") != source_root:
        errors.append("ledger inputs.source_root differs from source manifest")
    pin_map = plan["source_map"]
    sm = inputs.get("source_map") or {}
    if sm.get("path") != pin_map["path"] or sm.get("expected_sha256") != pin_map["sha256"] or sm.get("expected_byte_size") != int(pin_map["byte_size"]):
        errors.append("ledger inputs.source_map expectation differs from plan")
    if sm.get("sha256") != sm.get("expected_sha256") or sm.get("byte_size") != sm.get("expected_byte_size"):
        errors.append("ledger inputs.source_map actual differs from expected")
    if _source_file_sha(source_root, pin_map["path"]) != sm.get("expected_sha256"):
        errors.append("fixed source 103.map changed on disk")
    files = inputs.get("files") or []
    plan_inputs = {k: v for k, v in plan["input_hashes"].items() if k != "103.map"}
    if len(files) != 8:
        errors.append("ledger inputs.files count %d != 8" % len(files))
    names = [f.get("name") for f in files]
    if sorted(names) != sorted(plan_inputs):
        errors.append("ledger inputs.files names differ from plan")
    for entry in files:
        ref = plan_inputs.get(entry.get("name"))
        if ref is None:
            continue
        if entry.get("path") != ref["path"] or entry.get("expected_sha256") != ref["sha256"] or entry.get("expected_byte_size") != int(ref["byte_size"]):
            errors.append("ledger input %s expectation differs from plan" % entry.get("name"))
        if entry.get("sha256") != entry.get("expected_sha256") or entry.get("byte_size") != entry.get("expected_byte_size"):
            errors.append("ledger input %s actual differs from expected" % entry.get("name"))
        if _source_file_sha(source_root, ref["path"]) != ref["sha256"] or _source_file_size(source_root, ref["path"]) != int(ref["byte_size"]):
            errors.append("fixed source %s changed on disk" % entry.get("name"))

    # conversion
    conv = ledger.get("conversion") or {}
    if conv.get("deterministic") is not True:
        errors.append("conversion not deterministic")
    if conv.get("independent_runs") != int(plan["policy"]["independent_conversion_runs"]):
        errors.append("conversion independent_runs mismatch")
    if conv.get("run1_run2_byte_identical") is not True:
        errors.append("conversion run1/run2 not byte identical")
    if conv.get("conversion_dir") != plan["policy"]["conversion_output_dir"]:
        errors.append("conversion_dir differs from plan policy")
    if conv.get("stats_match_expected") is not True:
        errors.append("conversion stats_match_expected not true")
    _ref_ok(conv.get("evidence"), ctx, errors, "conversion.evidence")
    if conv.get("evidence", {}).get("path") != CONVERT_EVIDENCE_REL:
        errors.append("conversion.evidence path mismatch")
    plan_models = {m["stem"]: m for m in plan["models"]}
    conv_models = conv.get("models") or []
    if len(conv_models) != 8:
        errors.append("conversion models count %d != 8" % len(conv_models))
    seen_stems = set()
    for entry in conv_models:
        stem = entry.get("stem")
        seen_stems.add(stem)
        want = plan_models.get(stem)
        if want is None:
            errors.append("conversion unexpected model stem %r" % stem)
            continue
        if entry.get("gltf") != want["gltf"]:
            errors.append("conversion model %s gltf path differs from plan" % stem)
        if entry.get("sha256") != ctx.file_sha(want["gltf"]):
            errors.append("conversion model %s gltf sha differs from disk" % stem)
        if entry.get("byte_size") != ctx.file_size(want["gltf"]):
            errors.append("conversion model %s gltf byte_size differs from disk" % stem)
        for key in ("vertices", "triangles", "primitive_count", "material_names", "material_count"):
            if entry.get(key) != want[key]:
                errors.append("conversion model %s %s differs from plan" % (stem, key))
        if bool(entry.get("flip_v")) != bool(want["flip_v"]):
            errors.append("conversion model %s flip_v differs from plan" % stem)
        for key, pkey in (("bounds_min_m", "bounds_min_m"), ("bounds_max_m", "bounds_max_m")):
            mapped = [want[pkey][0], want[pkey][2], want[pkey][1]]
            got = entry.get(key) or [0, 0, 0]
            if len(got) != 3 or max(abs(float(got[i]) - float(mapped[i])) for i in range(3)) > 2e-4:
                errors.append("conversion model %s %s differs from plan bounds" % (stem, key))
    if seen_stems != set(plan_models):
        errors.append("conversion model stems differ from plan")

    # import
    imp = ledger.get("import") or {}
    if imp.get("run", {}).get("exit_code") != 0:
        errors.append("import run exit != 0")
    if imp.get("headless") is not True or imp.get("visible_window") is not False:
        errors.append("import must be headless with no visible window")
    if imp.get("launcher") != Path(core.LAUNCHER).name or imp.get("commandlet") != "pythonscript":
        errors.append("import launcher/commandlet not pinned")
    if imp.get("engine_version") != core.EXPECTED_ENGINE_VERSION:
        errors.append("import engine version mismatch")
    if imp.get("importer_class") != "unreal.AssetImportTask + unreal.InterchangeGenericAssetsPipeline":
        errors.append("import importer_class mismatch")
    if imp.get("pipeline_override_class") != "unreal.InterchangePipelineStackOverride":
        errors.append("import pipeline_override_class mismatch")
    if imp.get("ue_target_path") != plan["ue_import"]["ue_target_path"]:
        errors.append("import ue_target_path differs from plan")
    if imp.get("content_dir") != plan["ue_import"]["content_dir"]:
        errors.append("import content_dir differs from plan")
    if imp.get("target_dir_empty_before") is not True:
        errors.append("import target_dir_empty_before not true")
    for key in ("import_materials", "import_textures", "import_animations", "import_skeletal_meshes", "replace_existing"):
        if imp.get(key) is not False:
            errors.append("import %s must be false" % key)
    if int(imp.get("max_generated_asset_packages", 0)) != int(plan["policy"]["max_generated_asset_packages"]):
        errors.append("import max_generated_asset_packages differs from plan")
    counts = imp.get("counts") or {}
    expected_counts = plan["ue_import"]["expected_counts"]
    for key, value in expected_counts.items():
        if key == "max_generated_asset_packages":
            continue
        if counts.get(key) != value:
            errors.append("import counts.%s %r != %r" % (key, counts.get(key), value))
    if int(imp.get("asset_count", 0)) != int(expected_counts["total_packages"]):
        errors.append("import asset_count differs from expected total_packages")
    if int(counts.get("total_packages", 99)) > int(plan["policy"]["max_generated_asset_packages"]):
        errors.append("generated package cap exceeded")
    _ref_ok(imp.get("run_spec"), ctx, errors, "import.run_spec")
    if imp.get("run_spec", {}).get("path") != plan["ue_import"]["run_spec"]:
        errors.append("import.run_spec path mismatch")
    _ref_ok(imp.get("run_output"), ctx, errors, "import.run_output")
    if imp.get("run_output", {}).get("path") != plan["ue_import"]["run_output"]:
        errors.append("import.run_output path mismatch")
    _ref_ok(imp.get("evidence"), ctx, errors, "import.evidence")
    if imp.get("evidence", {}).get("path") != IMPORT_EVIDENCE_REL:
        errors.append("import.evidence path mismatch")
    sources = imp.get("sources") or []
    if len(sources) != 8:
        errors.append("import sources count %d != 8" % len(sources))
    source_by_stem = {s.get("stem"): s for s in sources}
    for stem, want in plan_models.items():
        src = source_by_stem.get(stem)
        if src is None:
            errors.append("import sources missing stem %s" % stem)
            continue
        if src.get("gltf_path") != want["gltf"]:
            errors.append("import source %s gltf_path differs from plan" % stem)
        if src.get("gltf_sha256") != ctx.file_sha(want["gltf"]):
            errors.append("import source %s gltf_sha256 differs from disk" % stem)
    packages = imp.get("packages") or []
    expected_names = list(plan["ue_import"]["expected_package_names"])
    expected_packages = list(plan["ue_import"]["expected_packages"])
    pkg_by_name = {p["asset_name"]: p for p in plan_models} if False else None
    if sorted(p.get("asset_name") for p in packages) != sorted(expected_names):
        errors.append("import packages asset_names differ from plan")
    if len(packages) != 8:
        errors.append("import packages count %d != 8" % len(packages))
    target_root = plan["ue_import"]["ue_target_path"].rstrip("/")
    content_dir = plan["ue_import"]["content_dir"]
    for p in packages:
        name = p.get("asset_name")
        if p.get("asset_class") != "StaticMesh" or plan["ue_import"]["expected_asset_classes"].get(name) != "StaticMesh":
            errors.append("import package %r asset_class not StaticMesh" % name)
        exp_pkg = expected_packages[expected_names.index(name)] if name in expected_names else None
        if exp_pkg is not None and p.get("package") != exp_pkg:
            errors.append("import package %r package path differs from plan" % name)
        if not str(p.get("package", "")).startswith(target_root + "/"):
            errors.append("import package %r outside target root" % name)
        if p.get("object_path") != "%s.%s" % (p.get("package"), name):
            errors.append("import package %r object_path mismatch" % name)
        uasset = p.get("uasset") or {}
        if uasset.get("path") != "%s/%s.uasset" % (content_dir, name):
            errors.append("import package %r uasset path mismatch" % name)
        _ref_ok(uasset, ctx, errors, "import.%s.uasset" % name)
    on_disk = [f for f in ctx.content_dir_files(content_dir) if f.endswith(".uasset")]
    want_on_disk = sorted("%s/%s.uasset" % (content_dir, n) for n in expected_names)
    if sorted(on_disk) != want_on_disk:
        errors.append("P2 scene content dir uasset set differs from expected: %r" % on_disk)
    extra = [f for f in ctx.content_dir_files(content_dir) if not f.endswith(".uasset")]
    if extra:
        errors.append("P2 scene content dir has non-uasset files: %r" % extra)

    # readback
    rb = ledger.get("readback") or {}
    if rb.get("run", {}).get("exit_code") != 0:
        errors.append("readback run exit != 0")
    if rb.get("read_only") is not True or rb.get("import_api_called") is not False or rb.get("save_api_called") is not False:
        errors.append("readback must be read-only with no import/save")
    if rb.get("engine_version") != core.EXPECTED_ENGINE_VERSION:
        errors.append("readback engine version mismatch")
    if rb.get("ue_target_path") != plan["ue_import"]["ue_target_path"]:
        errors.append("readback ue_target_path differs from plan")
    _ref_ok(rb.get("evidence"), ctx, errors, "readback.evidence")
    if rb.get("evidence", {}).get("path") != READBACK_EVIDENCE_REL:
        errors.append("readback.evidence path mismatch")
    _ref_ok(rb.get("input"), ctx, errors, "readback.input")
    if rb.get("input", {}).get("path") != plan["readback"]["input"]:
        errors.append("readback.input path mismatch")
    _ref_ok(rb.get("output"), ctx, errors, "readback.output")
    if rb.get("output", {}).get("path") != plan["readback"]["output"]:
        errors.append("readback.output path mismatch")
    if int(rb.get("expected_mesh_readback", 0)) != int(plan["readback"]["expected_mesh_readback"]):
        errors.append("readback expected_mesh_readback differs from plan")
    if int(rb.get("readback_ok_count", -1)) != int(plan["readback"]["expected_mesh_readback"]):
        errors.append("readback_ok_count %r != expected" % rb.get("readback_ok_count"))
    if rb.get("tolerance") != plan["readback"]["tolerance"]:
        errors.append("readback tolerance differs from plan")
    tol = plan["readback"]["tolerance"]
    scanned = rb.get("packages_scanned") or []
    if len(scanned) != 8 or set(scanned) != set(expected_packages):
        errors.append("readback packages_scanned differs from expected packages")
    meshes = rb.get("meshes") or []
    if len(meshes) != 8:
        errors.append("readback meshes count %d != 8" % len(meshes))
    mesh_stems = set()
    for m in meshes:
        stem = m.get("stem")
        mesh_stems.add(stem)
        want = plan_models.get(stem)
        if want is None:
            errors.append("readback unexpected mesh stem %r" % stem)
            continue
        if m.get("package_name") != "%s/%s" % (target_root, stem):
            errors.append("readback mesh %s package_name mismatch" % stem)
        if m.get("object_path") != "%s/%s.%s" % (target_root, stem, stem):
            errors.append("readback mesh %s object_path mismatch" % stem)
        if m.get("class_name") != "StaticMesh":
            errors.append("readback mesh %s class_name not StaticMesh" % stem)
        if m.get("vertex_count") != want["vertices"]:
            errors.append("readback mesh %s vertex_count %r != %r" % (stem, m.get("vertex_count"), want["vertices"]))
        if m.get("triangle_count") != want["triangles"]:
            errors.append("readback mesh %s triangle_count %r != %r" % (stem, m.get("triangle_count"), want["triangles"]))
        if m.get("vertex_instance_count") != int(want["triangles"]) * 3 or m.get("vertex_instance_count") != m.get("uv_corner_count"):
            errors.append("readback mesh %s vertex_instance_count/uv_corner_count mismatch" % stem)
        if m.get("position_bad") != 0 or float(m.get("position_max_err_cm", 1e9)) > float(tol["position_cm"]):
            errors.append("readback mesh %s vertex position error beyond tolerance" % stem)
        if m.get("triangle_bad") != 0 or m.get("winding_bad") != 0:
            errors.append("readback mesh %s triangle/winding error" % stem)
        if m.get("uv_bad") != 0 or float(m.get("uv_max_err", 1e9)) > float(tol["uv"]):
            errors.append("readback mesh %s UV error beyond tolerance" % stem)
        if m.get("uv_channels") is None:
            if not m.get("uv_channels_note"):
                errors.append("readback mesh %s uv_channels null without note" % stem)
        elif int(m.get("uv_channels")) != int(plan["readback"]["expected_uv_channels"]):
            errors.append("readback mesh %s uv_channels %r != expected" % (stem, m.get("uv_channels")))
        if m.get("material_slot_count") != want["material_count"]:
            errors.append("readback mesh %s material_slot_count %r != %r" % (stem, m.get("material_slot_count"), want["material_count"]))
        if m.get("slot_names_match") is not True:
            errors.append("readback mesh %s slot_names_match not true" % stem)
        bindings = m.get("placeholder_bindings") or []
        if len(bindings) != int(m.get("material_slot_count", -1)) or not all(b is True for b in bindings):
            errors.append("readback mesh %s placeholder bindings incomplete" % stem)
        if m.get("all_placeholder_bindings") is not True:
            errors.append("readback mesh %s all_placeholder_bindings not true" % stem)
        if m.get("bounds_bad") != 0 or float(m.get("bounds_max_err_cm", 1e9)) > float(m.get("bounds_tolerance_cm", 0)):
            errors.append("readback mesh %s bounds error beyond tolerance" % stem)
        if float(m.get("bounds_tolerance_cm", 0)) <= 0 or m.get("mesh_bounds_ok") is not True:
            errors.append("readback mesh %s mesh_bounds_ok/tolerance invalid" % stem)
        if m.get("errors") or m.get("ok") is not True:
            errors.append("readback mesh %s not ok or has errors" % stem)
    if mesh_stems != set(plan_models):
        errors.append("readback mesh stems differ from plan")

    # map
    mp = ledger.get("map") or {}
    if mp.get("run", {}).get("exit_code") != 0:
        errors.append("map run exit != 0")
    if mp.get("engine_version") != core.EXPECTED_ENGINE_VERSION:
        errors.append("map engine version mismatch")
    map_plan = plan["map"]
    if mp.get("package_path") != map_plan["package_path"]:
        errors.append("map package_path differs from plan")
    if mp.get("umap_rel") != map_plan["file"]:
        errors.append("map umap_rel differs from plan")
    if mp.get("created_level") is not True or mp.get("saved") is not True:
        errors.append("map created_level/saved not true")
    _ref_ok(mp.get("evidence"), ctx, errors, "map.evidence")
    if mp.get("evidence", {}).get("path") != MAP_EVIDENCE_REL:
        errors.append("map.evidence path mismatch")
    _ref_ok(mp.get("run_spec"), ctx, errors, "map.run_spec")
    if mp.get("run_spec", {}).get("path") != map_plan["run_spec"]:
        errors.append("map.run_spec path mismatch")
    _ref_ok(mp.get("run_output"), ctx, errors, "map.run_output")
    if mp.get("run_output", {}).get("path") != map_plan["run_output"]:
        errors.append("map.run_output path mismatch")
    if int(mp.get("static_mesh_actor_count", -1)) != int(map_plan["static_mesh_actor_count"]):
        errors.append("map static_mesh_actor_count %r != %r" % (mp.get("static_mesh_actor_count"), map_plan["static_mesh_actor_count"]))
    if int(mp.get("placements_ok", -1)) != int(map_plan["static_mesh_actor_count"]):
        errors.append("map placements_ok %r != %r" % (mp.get("placements_ok"), map_plan["static_mesh_actor_count"]))
    umap = mp.get("umap") or {}
    if umap.get("path") != map_plan["file"]:
        errors.append("map.umap path differs from plan")
    _ref_ok(umap, ctx, errors, "map.umap")
    if mp.get("placeholder_refs"):
        errors.append("map placeholder_refs not empty")
    actors = mp.get("actors") or []
    if len(actors) != 36:
        errors.append("map actors count %d != 36" % len(actors))
    placements = plan["placements"]
    by_label = {pl["label"]: pl for pl in placements}
    seen_labels = set()
    for actor in actors:
        label = actor.get("label")
        seen_labels.add(label)
        pl = by_label.get(label)
        if pl is None:
            errors.append("map unexpected actor label %r" % label)
            continue
        stem = pl["model"]
        expected_mesh = "%s/%s.%s" % (target_root, stem, stem)
        if actor.get("stem") != stem:
            errors.append("map actor %s stem %r != %r" % (label, actor.get("stem"), stem))
        if actor.get("class") != "StaticMeshActor":
            errors.append("map actor %s class %r != StaticMeshActor" % (label, actor.get("class")))
        if actor.get("mesh") != expected_mesh:
            errors.append("map actor %s mesh %r != %r" % (label, actor.get("mesh"), expected_mesh))
        loc = actor.get("location") or [0, 0, 0]
        rot = actor.get("rotation_pitch_yaw_roll") or [0, 0, 0]
        sc = actor.get("scale") or [0, 0, 0]
        loc_err = max(abs(float(loc[i]) - float(pl["location"][i])) for i in range(3))
        rot_err = max(
            abs(float(rot[0]) - float(pl["rotation"][1])),
            angle_diff_deg(float(rot[1]), float(pl["rotation"][2])),
            angle_diff_deg(float(rot[2]), float(pl["rotation"][0])),
        )
        sc_err = max(abs(float(sc[i]) - float(pl["scale"][i])) for i in range(3))
        if loc_err > 0.01 or float(actor.get("location_err_cm", 999)) > 0.01:
            errors.append("map actor %s location differs from placement" % label)
        if rot_err > 0.01 or float(actor.get("rotation_err_deg", 999)) > 0.01:
            errors.append("map actor %s rotation differs from placement" % label)
        if sc_err > 0.001 or float(actor.get("scale_err", 999)) > 0.001:
            errors.append("map actor %s scale differs from placement" % label)
        if bool(actor.get("cast_shadow")) != bool(pl["cast_shadow"]):
            errors.append("map actor %s cast_shadow differs from placement" % label)
        if actor.get("ok") is not True:
            errors.append("map actor %s ok not true" % label)
    if seen_labels != set(by_label):
        errors.append("map actor labels differ from plan placements")
    cam = mp.get("diagnostic_camera") or {}
    cam_plan = map_plan["diagnostic_camera"]
    if cam.get("label") != cam_plan["label"] or cam.get("class") != "CameraActor":
        errors.append("map diagnostic camera label/class mismatch")
    if cam.get("diagnostic_only") is not True or cam.get("original_camera_or_fov_claim") is not False:
        errors.append("map diagnostic camera flags mismatch")
    cam_loc = cam.get("location") or [0, 0, 0]
    cam_rot = cam.get("rotation") or [0, 0, 0]
    if max(abs(float(cam_loc[i]) - float(cam_plan["location"][i])) for i in range(3)) > 0.01:
        errors.append("map diagnostic camera location mismatch")
    if max(abs(float(cam_rot[i]) - float(cam_plan["rotation"][i])) for i in range(3)) > 0.01:
        errors.append("map diagnostic camera rotation mismatch")
    expected_lights = sorted((l["label"], "DirectionalLight" if l["kind"] == "directional" else "SkyLight") for l in map_plan["lights"])
    got_lights = sorted((l.get("label"), l.get("class")) for l in (mp.get("lights") or []))
    if got_lights != expected_lights:
        errors.append("map lights differ from plan: %r != %r" % (got_lights, expected_lights))
    actor_blob = json.dumps(actors, ensure_ascii=False).lower()
    for prefix in map_plan["placeholder_asset_roots"]:
        if prefix.lower() in actor_blob:
            errors.append("map actors reference placeholder root %s" % prefix)

    # baselines
    baselines = ledger.get("baselines") or {}
    for group_key, policy_key in (("p1_immutable", "p1_immutable_packages"), ("p2_01_immutable", "p2_character_immutable_packages")):
        group = baselines.get(group_key) or {}
        items = plan["policy"][policy_key]
        files = group.get("files") or []
        if len(files) != len(items):
            errors.append("baseline %s file count %d != %d" % (group_key, len(files), len(items)))
        if group.get("all_unchanged") is not True:
            errors.append("baseline %s all_unchanged not true" % group_key)
        for entry, item in zip(files, items):
            if entry.get("path") != item["path"]:
                errors.append("baseline %s path mismatch: %r" % (group_key, entry.get("path")))
            if entry.get("expected_sha256") != item["sha256"] or entry.get("expected_byte_size") != int(item["byte_size"]):
                errors.append("baseline %s expectation tampered: %s" % (group_key, item["path"]))
            if entry.get("sha256") != item["sha256"] or entry.get("byte_size") != int(item["byte_size"]):
                errors.append("baseline %s recorded sha/size differs: %s" % (group_key, item["path"]))
            if ctx.file_sha(item["path"]) != item["sha256"]:
                errors.append("baseline %s file changed on disk: %s" % (group_key, item["path"]))
            if ctx.file_size(item["path"]) != int(item["byte_size"]):
                errors.append("baseline %s file size changed on disk: %s" % (group_key, item["path"]))
            if entry.get("unchanged") is not True:
                errors.append("baseline %s entry unchanged not true: %s" % (group_key, item["path"]))
    b_map = baselines.get("p2_01_map") or {}
    map_item = plan["policy"]["p2_character_map_immutable"]
    if b_map.get("path") != map_item["path"]:
        errors.append("baseline p2_01_map path mismatch")
    if b_map.get("expected_sha256") != map_item["sha256"] or b_map.get("expected_byte_size") != int(map_item["byte_size"]):
        errors.append("baseline p2_01_map expectation tampered")
    if b_map.get("sha256") != map_item["sha256"] or b_map.get("byte_size") != int(map_item["byte_size"]):
        errors.append("baseline p2_01_map recorded sha/size differs")
    if ctx.file_sha(map_item["path"]) != map_item["sha256"]:
        errors.append("baseline p2_01_map changed on disk")
    if b_map.get("unchanged") is not True:
        errors.append("baseline p2_01_map unchanged not true")

    # holdouts / evidence paths
    holdouts = ledger.get("holdouts") or []
    plan_holdouts = plan["holdouts"]
    if [h.get("id") for h in holdouts] != [h["id"] for h in plan_holdouts]:
        errors.append("holdout ids differ from plan")
    for h, ph in zip(holdouts, plan_holdouts):
        if h.get("status") != "holdout":
            errors.append("holdout %r status must stay holdout" % h.get("id"))
        if h.get("detail") != ph["detail"]:
            errors.append("holdout %r detail differs from plan" % h.get("id"))
    expected_paths = [CONVERT_EVIDENCE_REL, IMPORT_EVIDENCE_REL, READBACK_EVIDENCE_REL, MAP_EVIDENCE_REL]
    if (ledger.get("evidence_paths") or []) != expected_paths:
        errors.append("evidence_paths differ from expected four evidence files")

    # candidate-only scan: holdout prose copied from plan may explain exclusions
    scan = copy.deepcopy(ledger)
    plan_details = {h["detail"] for h in plan_holdouts}
    for h in scan.get("holdouts") or []:
        if isinstance(h, dict) and h.get("detail") in plan_details:
            h["detail"] = ""
    blob = json.dumps(scan, ensure_ascii=False).lower()
    candidate_tokens = list(plan["policy"].get("candidate_only_files_excluded") or [])
    for cand in candidate_tokens:
        token = str(cand).split("/")[-1].lower()
        if token in blob:
            errors.append("ledger references candidate-only file %r" % cand)
    if ".dds" in blob:
        errors.append("ledger references candidate-only .dds token")
    return errors


def cmd_check() -> int:
    ledger = read_json(LEDGER_REL)
    plan = read_json(PLAN_REL)
    ctx = core.DiskContext()
    errors = audit_ledger(ledger, ctx, plan)
    if errors:
        print("ORIGINAL_REPLICA_P2_SCENE: FAIL (%d issues)" % len(errors))
        for e in errors[:60]:
            print("  - " + e)
        return 1
    rb = ledger["readback"]
    print(
        "ORIGINAL_REPLICA_P2_SCENE: PASS meshes=8 placements=36 scene_readback=%d/%d runtime_claims=%d placeholder_refs=%d"
        % (
            int(rb.get("readback_ok_count", 0)),
            int(rb.get("expected_mesh_readback", 0)),
            int(ledger.get("runtime_claims", 0)),
            int(ledger.get("placeholder_refs", 0)),
        )
    )
    return 0


# -------------------------------------------------------------------- self-test --

def cmd_self_test() -> int:
    ledger = read_json(LEDGER_REL)
    plan = read_json(PLAN_REL)
    base_ctx = core.DiskContext()
    base_errors = audit_ledger(ledger, base_ctx, plan)
    if base_errors:
        print("SELF-TEST: base ledger is not clean: %s" % " | ".join(base_errors[:6]))
        return 1

    mutations = []

    def mutate(name, fn, ctx=None):
        mutations.append((name, fn, ctx))

    def m_drop_mesh(doc):
        doc["import"]["packages"] = doc["import"]["packages"][:-1]

    def m_drop_placement(doc):
        doc["map"]["actors"] = doc["map"]["actors"][:-1]

    def m_actor_location(doc):
        doc["map"]["actors"][0]["location"][0] = float(doc["map"]["actors"][0]["location"][0]) + 500.0

    def m_actor_rotation(doc):
        doc["map"]["actors"][0]["rotation_pitch_yaw_roll"][1] = float(doc["map"]["actors"][0]["rotation_pitch_yaw_roll"][1]) + 45.0

    def m_actor_scale(doc):
        doc["map"]["actors"][0]["scale"][0] = float(doc["map"]["actors"][0]["scale"][0]) + 1.0

    def m_slot_count(doc):
        doc["readback"]["meshes"][0]["material_slot_count"] = 2

    def m_vertex_error(doc):
        doc["readback"]["meshes"][0]["position_max_err_cm"] = 0.05

    def m_uv_error(doc):
        doc["readback"]["meshes"][0]["uv_max_err"] = 0.01

    def m_bounds_error(doc):
        mesh = doc["readback"]["meshes"][0]
        mesh["bounds_max_err_cm"] = float(mesh["bounds_tolerance_cm"]) + 1.0

    def m_formal(doc):
        doc["formal_import_admitted"] = True

    def m_runtime(doc):
        doc["runtime_claims"] = 1

    def m_placeholder_actor(doc):
        doc["map"]["actors"][0]["mesh"] = "/Engine/BasicShapes/Cube.Cube"

    def m_candidate_ref(doc):
        doc["import"]["sources"][0]["gltf_path"] = "extracted/monster/boss_mob01.dds"

    def m_missing_map_actor(doc):
        doc["map"]["actors"] = []
        doc["map"]["static_mesh_actor_count"] = 0
        doc["map"]["placements_ok"] = 0

    def m_umap_placeholder_sha(doc):
        doc["map"]["umap"]["sha256"] = "0" * 64

    def m_verdict_fail(doc):
        doc["verdict"] = "fail"

    def m_plan_sha(doc):
        doc["plan"]["sha256"] = "0" * 64

    def m_p1_sha(doc):
        doc["baselines"]["p1_immutable"]["files"][0]["sha256"] = "0" * 64

    def m_p2_01_sha(doc):
        doc["baselines"]["p2_01_map"]["sha256"] = "0" * 64

    def m_import_flag(doc):
        doc["import"]["import_materials"] = True

    def m_holdout_status(doc):
        doc["holdouts"][0]["status"] = "resolved"

    mutate("one P2 mesh package dropped", m_drop_mesh)
    mutate("one map placement dropped", m_drop_placement)
    mutate("map actor location changed", m_actor_location)
    mutate("map actor rotation changed", m_actor_rotation)
    mutate("map actor scale changed", m_actor_scale)
    mutate("readback slot count changed", m_slot_count)
    mutate("readback vertex position error over tolerance", m_vertex_error)
    mutate("readback UV error over tolerance", m_uv_error)
    mutate("readback bounds error over tolerance", m_bounds_error)
    mutate("formal_import_admitted promoted true", m_formal)
    mutate("runtime_claims promoted to 1", m_runtime)
    mutate("map actor references /Engine/BasicShapes placeholder", m_placeholder_actor)
    mutate("ledger references candidate-only .dds file", m_candidate_ref)
    mutate("map missing all actors", m_missing_map_actor)
    mutate("staging umap sha replaced by placeholder", m_umap_placeholder_sha)
    mutate("ledger verdict set to fail", m_verdict_fail)
    mutate("plan sha tampered", m_plan_sha)
    mutate("P1 baseline sha tampered", m_p1_sha)
    mutate("P2-01 map baseline sha tampered", m_p2_01_sha)
    mutate("import_materials promoted true", m_import_flag)
    mutate("holdout resolved", m_holdout_status)

    class ChangedP1Context(core.DiskContext):
        def file_sha(self, rel):
            if str(rel).startswith("Content/OriginalClient/P1/"):
                return "f" * 64
            return super().file_sha(rel)

    class ChangedGltfContext(core.DiskContext):
        def file_sha(self, rel):
            if rel == plan["models"][0]["gltf"]:
                return "e" * 64
            return super().file_sha(rel)

    class ChangedUmapContext(core.DiskContext):
        def file_sha(self, rel):
            if rel == plan["map"]["file"]:
                return "d" * 64
            return super().file_sha(rel)

    mutate("P1 package changed on disk (context)", lambda doc: None, ChangedP1Context())
    mutate("converted glTF changed on disk (context)", lambda doc: None, ChangedGltfContext())
    mutate("staging map changed on disk (context)", lambda doc: None, ChangedUmapContext())

    rejected = 0
    leaks = []
    for name, fn, ctx in mutations:
        doc = copy.deepcopy(ledger)
        fn(doc)
        errors = audit_ledger(doc, ctx if ctx is not None else base_ctx, plan)
        if errors:
            rejected += 1
        else:
            leaks.append(name)
    if leaks:
        print("SELF-TEST: FAIL - false promotions accepted: %s" % ", ".join(leaks))
        return 1
    print("ORIGINAL_REPLICA_P2_SCENE: SELF-TEST %d false promotions rejected" % rejected)
    return 0


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1 or args[0] not in ("--convert", "--import", "--readback", "--map", "--assemble", "--check", "--self-test"):
        print("usage: py Tools/original_import/p2_scene.py --convert|--import|--readback|--map|--assemble|--check|--self-test")
        return 64
    command = args[0]
    try:
        if command == "--convert":
            return cmd_convert()
        if command == "--import":
            return cmd_import()
        if command == "--readback":
            return cmd_readback()
        if command == "--map":
            return cmd_map()
        if command == "--assemble":
            return cmd_assemble()
        if command == "--check":
            return cmd_check()
        return cmd_self_test()
    except GateError as exc:
        print("P2_SCENE: GATE ERROR: %s" % exc)
        return 3


if __name__ == "__main__":
    sys.exit(main())
