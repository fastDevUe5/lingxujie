"""Build C01-C04 static consumer-evidence pack from research artifacts.

Read-only against the research workspace; writes only evidence JSON under
Docs/recon. No network, no game client process, no UE content mutation.
Run: source Tools/env.sh && py Tools/recon_c_pack.py
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = Path(r"C:\Users\tk\Desktop\moxiang-study")
R = RESEARCH / "Reports"
OUT = ROOT / "Docs" / "recon"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(RESEARCH / "Tools"))
import legacy_containers  # noqa: E402

ROOTS = {
    "pak:Map.pak#1040:3.map": "3.map",
    "pak:Map.pak#141:17.map": "17.map",
    "pak:monster.pak#3158:boss01.chx": "boss01.chx",
    "pak:Character.pak#676:m_donew.chx": "m_donew.chx",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8") if line.strip()]


def c01(payloads: dict[str, dict]) -> dict:
    edges = load_jsonl(R / "reference-edges.jsonl")
    by_source: dict[str, list[dict]] = defaultdict(list)
    for edge in edges:
        by_source[edge["source_identity"]].append(edge)
    result = {}
    for root, label in ROOTS.items():
        seen = {root}
        queue = deque([root])
        edge_count = 0
        unresolved = 0
        resolved = 0
        missing_targets = Counter()
        while queue:
            source = queue.popleft()
            for edge in by_source.get(source, []):
                edge_count += 1
                if edge.get("status") == "resolved" and edge.get("target_identity"):
                    resolved += 1
                    target = edge["target_identity"]
                    if target not in seen:
                        seen.add(target)
                        queue.append(target)
                else:
                    unresolved += 1
                    missing_targets[(edge.get("normalized_reference"), edge.get("status"))] += 1
        root_record = payloads.get(root)
        root_path = RESEARCH / root_record["output_path"] if root_record else None
        root_hash_ok = bool(root_record and root_path and root_path.exists()
                            and sha256(root_path) == root_record["payload_sha256"])
        required = []
        missing_files = []
        for identity in sorted(seen):
            record = payloads.get(identity)
            if not record:
                missing_files.append(identity)
                continue
            path = RESEARCH / record["output_path"]
            good = path.exists() and sha256(path) == record["payload_sha256"]
            required.append({"identity": identity, "name": record["name"],
                             "logical_path": record["output_path"],
                             "size": record["payload_size"],
                             "sha256": record["payload_sha256"], "hash_ok": good})
            if not good:
                missing_files.append(identity)
        result[root] = {
            "label": label, "reachable_identity_count": len(seen),
            "reference_edge_occurrences": edge_count,
            "resolved_occurrences": resolved,
            "unresolved_or_ambiguous_occurrences": unresolved,
            "identity_resolution_complete": unresolved == 0 and not missing_files,
            "root_hash_verified_against_manifest": root_hash_ok,
            "extracted_file_hash_failures": missing_files,
            "missing_references_top": [
                {"reference": ref, "status": status, "occurrences": count}
                for (ref, status), count in missing_targets.most_common(20)],
            "required_nodes": required,
            "status": "verified" if root_hash_ok and unresolved == 0 and not missing_files else "partial",
            "reason": ("root hash and full recursive closure extracted"
                       if root_hash_ok and unresolved == 0 and not missing_files
                       else "root hash is verified but recursive closure contains missing/ambiguous references; missing nodes are not imported or substituted"),
        }
    closure = json.loads((R / "reference-closure.json").read_text(encoding="utf-8"))
    summary = {
        "source_manifest_sha256": closure["source_sha256"],
        "payload_records": closure["payload_record_count"],
        "source_records": closure["source_records"],
        "references": closure["references"],
        "identity_resolution_ratio": closure["identity_resolution_ratio"],
        "maps": closure["map_closure"],
        "texture_closure": closure["texture_closure"],
        "global_unresolved_reference_count": len(closure["unresolved_references"]),
    }
    return {"C01": {"status": "partial", "acceptance": "selected roots recursive identity closure, extracted file hashes, and explicit missing leaves", "roots": result, "global_summary": summary,
                         "limitations": ["identity closure is not original loader runtime binding", "a resolved identity is never proof of animation/material slot interpretation"]}}


def bbox_mod(path: Path) -> dict:
    data = path.read_bytes()
    pos = 28
    object_num, material_num = struct.unpack_from("<2I", data, 4)
    pos += material_num * (8 + 1444)
    boxes = []
    for _ in range(object_num):
        marker, size = struct.unpack_from("<2I", data, pos)
        pos += 8
        body = pos
        child_count, parent_index = struct.unpack_from("<2I", data, body + 188)
        position_marker = marker == 0xF4000000
        if position_marker:
            mesh = body + 324 + child_count * 4
            header = struct.unpack_from("<7I", data, mesh)
            vertex_count = header[1]
            pos_start = mesh + 48
            if vertex_count:
                coords = struct.unpack_from("<" + "f" * (vertex_count * 3), data, pos_start)
                if all(math.isfinite(v) for v in coords):
                    xs, ys, zs = coords[0::3], coords[1::3], coords[2::3]
                    boxes.append({"object_index": struct.unpack_from("<I", data, body)[0],
                                  "vertex_count": vertex_count,
                                  "min": [min(xs), min(ys), min(zs)],
                                  "max": [max(xs), max(ys), max(zs)]})
        pos += size
    if not boxes:
        return {"status": "blocked", "reason": "no mesh positions decoded"}
    mins = [min(b["min"][i] for b in boxes) for i in range(3)]
    maxs = [max(b["max"][i] for b in boxes) for i in range(3)]
    return {"status": "verified_local_vertex_bbox", "bbox_min": mins, "bbox_max": maxs,
            "extents": [maxs[i] - mins[i] for i in range(3)],
            "meshes_with_positions": len(boxes),
            "bbox_basis": "raw mesh-local vertex positions summed over mesh objects; NODE_TM and skeleton/animation transforms are NOT applied, so this is not a runtime world AABB or height"}


def map_rows(target: str) -> dict:
    rows = [r for r in load_jsonl(R / "map-transform-objects.jsonl") if r.get("map") == target]
    xs = [r["translation_3"][0] for r in rows]
    ys = [r["translation_3"][1] for r in rows]
    zs = [r["translation_3"][2] for r in rows]
    scales = [r["scale_3"] for r in rows]
    return {"object_rows": len(rows),
            "distinct_source_names": len({r.get("source_name") for r in rows}),
            "translation_min": [min(xs), min(ys), min(zs)] if rows else None,
            "translation_max": [max(xs), max(ys), max(zs)] if rows else None,
            "scale_min": [min(s[i] for s in scales) for i in range(3)] if scales else None,
            "scale_max": [max(s[i] for s in scales) for i in range(3)] if scales else None,
            "source_name_examples": sorted({r.get("source_name") for r in rows})[:12],
            "rows": rows}


def c02(payloads: dict[str, dict]) -> dict:
    out = {}
    for identity in ("pak:monster.pak#3158:boss01.chx", "pak:Character.pak#676:m_donew.chx"):
        rec = payloads[identity]
        parsed = legacy_containers.parse_chx_chr((RESEARCH / rec["output_path"]).read_bytes())
        models = []
        for model in parsed["models"]:
            def section(name):
                value = model.get(name)
                return None if value is None else {
                    "declared": value["declared"],
                    "parsed": len(value["references"]),
                    "references": value["references"],
                }
            models.append({"name": model["name"], "motions": section("motions"),
                           "materials": section("materials")})
        out[rec["name"]] = {"identity": identity, "sha256": rec["payload_sha256"],
                            "coverage_state": parsed["coverage_state"],
                            "structure_state": parsed["structure_state"],
                            "declared_model_count": parsed["declared_model_count"],
                            "models": models, "issues": parsed["issues"],
                            "status": "verified_structure" if not parsed["issues"] else "partial",
                            "limitations": ["CHX lists MOD/ANM/MTL reference names; it does not bind action names to animation time or prove a runtime fallback"]}
    ui = load_jsonl(R / "ui-records.jsonl")
    roles = Counter(r.get("role") for r in ui)
    states = Counter(r.get("coverage_state") for r in ui)
    interface = [r for r in ui if r.get("role") == "interface_script"]
    ui_summary = {"records": len(ui), "roles": roles.most_common(),
                  "coverage_states": states.most_common(),
                  "interface_script_records": len(interface),
                  "interface_script_examples": [{"identity": r["identity"], "logical_path": r.get("logical_path"), "coverage_state": r.get("coverage_state"), "detail_keys": sorted(r.get("detail", {}).keys())} for r in interface[:5]]}
    maps = {}
    for target, name in (("pak:Map.pak#1040:3.map", "3.map"), ("pak:Map.pak#141:17.map", "17.map")):
        maps[name] = map_rows(target)
    # Count payloads by extension from manifest (written entries).
    ext_counts = Counter(Path(rec["name"]).suffix.lower() for rec in payloads.values() if rec.get("state") != "missing")
    c02out = {"status": "partial", "acceptance": "selected CHX/model/action lists and selected map object transforms; UI rect/anchor/text-ID and full pet corpus remain blocked",
              "characters_and_monsters": out,
              "pet_components": {"status": "blocked", "reason": "55 pet CHX are only a corpus count in prior research; no verified per-pet component/action binding has been produced in this run. Do not claim pet data semantics."},
              "map_placements": maps,
              "ui_widget_semantics": {"status": "blocked", "summary": ui_summary,
                                       "reason": "UI record ledger only establishes container/coverage facts and interface_script payloads have no decoded control rectangles, anchors, or text IDs in this static pack. needs semantic decoder / runtime observation."},
              "payload_extension_counts_written": ext_counts.most_common(),
              "limits": ["map object rotation field is retained verbatim from research; its runtime application to CHX/STM is not established", "no UE import was executed by this script", "no frame/unit scale constant is asserted"]}
    return {"C02": c02out}


def c03() -> dict:
    census = json.loads((R / "table-column-census.json").read_text(encoding="utf-8"))
    checks = census["checks"]
    tables = []
    for t in census["tables"]:
        tables.append({"logical_path": t["logical_path"], "type": t["type"],
                       "version_base": t["version_base"], "rows": t["rows"],
                       "uniform_columns": t["uniform_columns"], "profiled": t["profiled"],
                       "status": t["status"], "encoding_heuristic": t["encoding_heuristic"]})
    return {"C03": {"status": "partial",
                    "acceptance": "all decoded table shapes counted; field names/types/game meanings cannot be inferred from shape alone",
                    "checks": checks, "table_count": len(tables),
                    "version_bases": checks["version_bases"],
                    "tables": tables,
                    "ue_import_spec": {"route": "Decoded rows -> UE UDataTable (FTableRowBase) or UPFD primary data asset only after field names and types are proven by a consumer path; shape-only tables must enter as staging JSON, not as named gameplay schemas",
                                       "blocked_until": ["column identity/type proof from disassembly or runtime consumer", "row key semantic proof", "C03 is not evidence for any current gameplay balance value"]},
                    "limits": census["limits"]}}


def c04(payloads: dict) -> dict:
    sizes = {}
    for name in ("m_donew.mod", "boss_01.mod"):
        rec = next(v for v in payloads.values() if v["name"].lower() == name)
        path = RESEARCH / rec["output_path"]
        sizes[name] = {"identity": f"pak:{rec['pak']}#{rec['index']}:{rec['name']}",
                       "sha256": rec["payload_sha256"], **bbox_mod(path)}
    return {"C04": {"status": "partial", "acceptance": "model-local raw vertex bbox and camera-node structural candidates; runtime camera activation/projection and scale unit blocked",
                    "models": sizes,
                    "camera_candidates": {"status": "reference_structure_only",
                                          "source": "Docs/recon/mod-camera-full-coverage.md",
                                          "client_wide_camera_objects": 8, "client_wide_camera_target_objects": 8,
                                          "selected_models_camera_objects": {"m_donew.mod": 0, "boss_01.mod": 0},
                                          "reason": "8 camera MODs exist client-wide structurally, but no verified evidence binds an active map camera, FOV, projection, or view offset to the first-person/third-person client at this location. needs runtime observation."},
                    "limits": ["raw local vertex bbox ignores NODE_TM and skinning; compare models only as diagnostic extents, not as validated character scale", "no map camera field exists in map-transform ledger (cam matches were camel substrings; actual camera count 0)"]}}


def main():
    payloads = {}
    for rec in load_jsonl(R / "extracted-payloads.jsonl"):
        key = f"pak:{rec['pak']}#{rec['index']}:{rec['name']}"
        payloads[key] = rec
    packs = {}
    packs.update(c01(payloads))
    packs.update(c02(payloads))
    packs.update(c03())
    packs.update(c04(payloads))
    for key, value in packs.items():
        (OUT / f"c-{key.lower().replace('c', 'c', 1)}.json").write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = {}
    c01v = packs["C01"]
    summary["C01"] = {k: v["reachable_identity_count"] for k, v in c01v["roots"].items()}
    summary["C02"] = {"models": {k: len(v["models"]) for k, v in packs["C02"]["characters_and_monsters"].items()},
                      "maps": {k: v["object_rows"] for k, v in packs["C02"]["map_placements"].items()},
                      "ui_blocked": packs["C02"]["ui_widget_semantics"]["status"]}
    summary["C03"] = packs["C03"]["checks"]
    summary["C04"] = {k: {"status": v.get("status"), "extents": v.get("extents"), "meshes": v.get("meshes_with_positions")} for k, v in packs["C04"]["models"].items()}
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
