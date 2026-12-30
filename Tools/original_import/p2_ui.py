"""LXJ-716 P2-03 original UI panel sample: decode -> build (UMG) -> readback -> ledger -> gates.

Every step is driven from Assets/OriginalClient/manifests/p2-ui-plan.json
(sha-pinned). The source is the fixed research corpus of 220 InterfaceScript
records (decoded through the research mhfile_codec); the sample panel is
gmopentalk.bin. The UMG asset route is the official one: a UDataTable
(DataTable JSON fill through DataTableFunctionLibrary) + a WidgetBlueprint
whose native parent (LXJOriginalPanelWidget : UUserWidget) builds the static
WidgetTree in RebuildWidget, read back through LXJOriginalPanelLibrary.
All generated assets stay under /Game/OriginalClient/P2/ui (2 packages <= 12).

Subcommands:
  --convert    decode the 220-file corpus, verify corpus stats, emit gmopentalk.dec + source-contract.json
  --build      official headless DataTable + WidgetBlueprint creation and fill
  --readback   official headless read-only readback + compare to the plan
  --assemble   build the P2-03 ledger from the three evidence files and evaluate it
  --check      re-read + re-audit the ledger; prints the gate line
  --self-test  prove the audit rejects false promotions / context swaps
"""
from __future__ import annotations

import copy
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "Tools" / "original_import") not in sys.path:
    sys.path.insert(0, str(ROOT / "Tools" / "original_import"))
import p2_character as core  # noqa: E402

CARD = "LXJ-716"
PHASE = "P2"
PLAN_REL = "Assets/OriginalClient/manifests/p2-ui-plan.json"
PLAN_SCHEMA_REL = "Assets/OriginalClient/manifests/p2-ui-plan.schema.json"
LEDGER_REL = "Assets/OriginalClient/manifests/p2-ui-ledger.json"
SCHEMA_REL = "Assets/OriginalClient/manifests/p2-ui-ledger.schema.json"

UE_BUILD_SCRIPT_REL = "Tools/original_import/ue_p2_ui_build.py"
UE_READBACK_SCRIPT_REL = "Tools/original_import/ue_p2_ui_readback.py"

EVID_ROOT_REL = "Saved/OriginalClient/p2-03"
CONVERT_DIR_REL = EVID_ROOT_REL + "/convert"
BUILD_DIR_REL = EVID_ROOT_REL + "/build"
READBACK_DIR_REL = EVID_ROOT_REL + "/readback"
CONVERT_EVIDENCE_REL = CONVERT_DIR_REL + "/convert-evidence.json"
IMPORT_EVIDENCE_REL = BUILD_DIR_REL + "/import-evidence.json"
READBACK_EVIDENCE_REL = READBACK_DIR_REL + "/readback-evidence.json"

BASELINE_SPECS = (
    ("p1", "Content/OriginalClient/P1", "rglob", "*.uasset"),
    ("p2_01_character", "Content/OriginalClient/P2/boss01_sample", "glob", "*.uasset"),
    ("p2_01_map", "Content/Maps/OriginalClient", "glob", "L_OriginalClient_P2Character.umap"),
    ("p2_02_scene", "Content/OriginalClient/P2/scene103", "glob", "*.uasset"),
    ("p2_02_map", "Content/Maps/OriginalClient", "glob", "L_OriginalClient_P2Scene.umap"),
)

ROW_FIELDS = ("WidgetClass", "DisplayText", "SourceBlockType", "SourceId", "EvidenceGrade")


class GateError(Exception):
    pass


def read_json(rel_or_path):
    path = rel_or_path if isinstance(rel_or_path, Path) else ROOT / rel_or_path
    return core.read_json(path)


def write_json(rel, doc):
    core.write_json(ROOT / rel, doc)


def sha256_bytes(data: bytes) -> str:
    return core.sha256_bytes(data)


def norm_rel(text) -> str:
    """Normalize a repo-relative or absolute path string to forward slashes."""
    return Path(str(text)).as_posix()


def plan_schema_check(plan) -> list:
    schema = read_json(PLAN_SCHEMA_REL)
    return ["plan schema: %s" % e for e in core.validate_schema(plan, schema)]


def load_plan():
    plan = read_json(PLAN_REL)
    errs = plan_schema_check(plan)
    if errs:
        raise GateError("plan schema failed: " + "; ".join(errs[:8]))
    return plan


class UiDiskContext:
    """Disk view used by the audit; tests override shas / add phantom files."""

    def __init__(self, sha_overrides=None, extra_content_files=None, extra_baseline_names=None):
        self.sha_overrides = dict(sha_overrides or {})
        self.extra_content_files = list(extra_content_files or [])
        self.extra_baseline_names = {k: list(v) for k, v in (extra_baseline_names or {}).items()}

    def path(self, rel) -> Path:
        p = Path(str(rel))
        return p if p.is_absolute() else ROOT / p

    def is_file(self, rel) -> bool:
        return self.path(rel).is_file()

    def sha(self, rel) -> str:
        key = norm_rel(rel)
        if key in self.sha_overrides:
            return self.sha_overrides[key]
        return core.sha256_file(self.path(rel))

    def size(self, rel) -> int:
        return self.path(rel).stat().st_size

    def ref(self, rel) -> dict:
        if not self.is_file(rel):
            raise GateError("file_ref target missing: %s" % rel)
        return {"path": norm_rel(rel), "sha256": self.sha(rel), "byte_size": self.size(rel)}

    def content_dir_files(self, content_dir) -> list:
        base = ROOT / content_dir
        names = sorted(p.name for p in base.glob("*.uasset")) if base.is_dir() else []
        names = sorted(set(names) | set(self.extra_content_files))
        return names

    def baseline_names(self, group, base, mode, pattern) -> list:
        p = ROOT / base
        if mode == "rglob":
            files = sorted(p.rglob(pattern)) if p.is_dir() else []
        else:
            files = sorted(p.glob(pattern)) if p.is_dir() else []
        names = [f.relative_to(ROOT).as_posix() for f in files if f.is_file()]
        names += self.extra_baseline_names.get(group, [])
        return sorted(names)


# ------------------------------------------------------------- token parser ---

def normalize_ws(value: str) -> str:
    return " ".join(str(value).split())


def parse_ui_tokens(text: str) -> list:
    """Parse decoded InterfaceScript text into flat block records.

    Handles $TYPE [label] blocks closed by braces, #KEY value properties and
    @#KEY value commented properties; anything else raises GateError.
    """
    blocks = []
    stack = []
    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s == "{":
            continue
        if s == "}":
            if not stack:
                raise GateError("unbalanced closing brace")
            stack.pop()
            continue
        if s.startswith("$"):
            head = s[1:].split(None, 1)
            btype = head[0]
            label = head[1].strip() if len(head) > 1 else ""
            idx = len(blocks)
            blocks.append({
                "block_type": btype,
                "label": label,
                "parent_index": stack[-1] if stack else -1,
                "id": "",
                "props": [],
                "commented": [],
            })
            stack.append(idx)
            continue
        if s.startswith("@"):
            if not stack:
                raise GateError("commented property outside a block")
            body = s[1:].strip()
            if not body:
                raise GateError("empty commented property")
            parts = body.split(None, 1)
            key = parts[0]
            val = normalize_ws(parts[1]) if len(parts) > 1 else ""
            blocks[stack[-1]]["commented"].append([key, val])
            continue
        if s.startswith("#"):
            if not stack:
                raise GateError("property outside a block")
            parts = s.split(None, 1)
            key = parts[0]
            val = normalize_ws(parts[1]) if len(parts) > 1 else ""
            blocks[stack[-1]]["props"].append([key, val])
            if key == "#ID":
                blocks[stack[-1]]["id"] = val.split()[0] if val else ""
            continue
        raise GateError("unexpected line: %r" % s[:40])
    if stack:
        raise GateError("unclosed block(s)")
    return blocks


def selection_check(blocks, text_bytes: bytes):
    try:
        text_bytes.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return False, "not_utf8"
    if len(blocks) != 3:
        return False, "block_count=%d" % len(blocks)
    roots = [b for b in blocks if b["parent_index"] == -1]
    if len(roots) != 1:
        return False, "root_count=%d" % len(roots)
    root = roots[0]
    if root["label"] != "":
        return False, "root_has_label"
    if not root["id"]:
        return False, "root_no_id"
    kids = [b for b in blocks if b["parent_index"] == blocks.index(root)]
    if len(kids) != 2:
        return False, "child_count=%d" % len(kids)
    kinds = sorted(b["block_type"] for b in kids)
    if kinds != ["STATIC", "TEXTAREA"]:
        return False, "child_types=%s" % kinds
    for kid in kids:
        if not kid["id"]:
            return False, "child_no_id"
    return True, "pass"


# ------------------------------------------------------------- convert ---

def cmd_convert() -> int:
    started = time.time()
    try:
        plan = load_plan()
        ctx = UiDiskContext()
        dec = plan["source"]["decoder"]
        dec_ref = ctx.ref(dec["path"])
        if dec_ref["sha256"] != dec["sha256"] or dec_ref["byte_size"] != dec["byte_size"]:
            raise GateError("research decoder pin mismatch: %r" % (dec_ref,))
        corpus_dir = Path(plan["source"]["corpus_dir"])
        if not corpus_dir.is_dir():
            raise GateError("corpus dir missing: %s" % corpus_dir)
        files = sorted(corpus_dir.glob("*.bin"))
        expected = plan["source"]["corpus_expected"]
        if len(files) != expected["files"]:
            raise GateError("corpus file count %d != %d" % (len(files), expected["files"]))

        sys.path.insert(0, str(Path(dec["path"]).parent))
        import mhfile_codec as codec  # noqa: E402

        if norm_rel(codec.__file__) != norm_rel(dec["path"]):
            raise GateError("imported codec is not the pinned decoder: %s" % codec.__file__)

        selected_name = plan["source"]["selection_expected"]["selected_file"]
        rows = []
        raw_total = 0
        payload_total = 0
        decoded_count = 0
        modes = {}
        bases = {}
        kinds = {}
        candidates = []
        selected = None
        for f in files:
            data = f.read_bytes()
            raw_total += len(data)
            status, reason, info, plain = codec.decode_record(data)
            row = {
                "file": f.name,
                "raw_sha256": sha256_bytes(data),
                "raw_byte_size": len(data),
                "status": status,
                "reason": reason or "",
                "mode": info.get("mode", ""),
                "version_base": info.get("version_base"),
                "decoded_sha256": sha256_bytes(plain),
                "decoded_byte_size": len(plain),
                "text_kind": codec.text_kind(plain),
                "rule_pass": False,
                "rule_reason": "",
            }
            if status == "decoded":
                decoded_count += 1
                payload_total += len(plain)
                modes[row["mode"]] = modes.get(row["mode"], 0) + 1
                bases[str(row["version_base"])] = bases.get(str(row["version_base"]), 0) + 1
                kinds[row["text_kind"]] = kinds.get(row["text_kind"], 0) + 1
                try:
                    text = plain.decode("utf-8")
                except UnicodeDecodeError:
                    text = plain.decode("cp949", errors="replace")
                try:
                    blocks = parse_ui_tokens(text)
                    ok, why = selection_check(blocks, plain)
                except GateError as exc:
                    blocks = None
                    ok, why = False, "parse:" + str(exc)
                row["rule_pass"] = bool(ok)
                row["rule_reason"] = why
                if ok:
                    candidates.append((len(plain), f.name))
                if f.name == selected_name:
                    selected = (f, data, plain, blocks, row)
            rows.append(row)

        if decoded_count != expected["decoded"]:
            raise GateError("decoded %d != %d" % (decoded_count, expected["decoded"]))
        stats = {
            "files": len(files),
            "decoded": decoded_count,
            "raw_bytes_total": raw_total,
            "payload_bytes_total": payload_total,
            "modes": dict(sorted(modes.items())),
            "version_base_counts": dict(sorted(bases.items())),
            "text_kinds": dict(sorted(kinds.items())),
        }
        if stats != {k: expected[k] for k in ("files", "decoded", "raw_bytes_total", "payload_bytes_total", "modes", "version_base_counts", "text_kinds")}:
            raise GateError("corpus stats mismatch: %r" % (stats,))
        candidates.sort(key=lambda item: (item[0], item[1]))
        sel_expected = plan["source"]["selection_expected"]
        if len(candidates) != sel_expected["candidates_passing"]:
            raise GateError("selection candidates %d != %d (%r)" % (len(candidates), sel_expected["candidates_passing"], candidates[:5]))
        if not candidates or candidates[0][1] != selected_name:
            raise GateError("selection tie-break changed: %r" % (candidates[:3],))
        if selected is None:
            raise GateError("selected file not found: " + selected_name)
        sel_file, sel_raw, sel_plain, sel_blocks, sel_row = selected
        if sel_row["raw_sha256"] != plan["source"]["source_file"]["sha256"] or sel_row["raw_byte_size"] != plan["source"]["source_file"]["byte_size"]:
            raise GateError("selected source file sha/size changed")
        if sha256_bytes(sel_plain) != plan["converted"]["decoded_file"]["sha256"] or len(sel_plain) != plan["converted"]["decoded_file"]["byte_size"]:
            raise GateError("selected decoded payload sha/size changed")
        if sel_blocks != plan["tokens"]:
            raise GateError("parsed tokens differ from plan.tokens")
        if sel_blocks[0]["block_type"] != sel_expected["selected_block_type"] or sel_blocks[0]["id"] != sel_expected["selected_block_id"]:
            raise GateError("selected block type/id changed")
        if len(sel_plain) != sel_expected["decoded_payload_bytes"]:
            raise GateError("selected payload bytes changed")

        out_dir = ROOT / plan["converted"]["output_dir"]
        out_dir.mkdir(parents=True, exist_ok=True)
        decoded_path = ROOT / plan["converted"]["decoded_file"]["path"]
        decoded_path.write_bytes(sel_plain)
        decoded_ref = ctx.ref(plan["converted"]["decoded_file"]["path"])
        if decoded_ref != plan["converted"]["decoded_file"]:
            raise GateError("decoded file pin mismatch after write: %r" % (decoded_ref,))

        contract_rel = plan["converted"]["source_contract"]
        contract = {
            "schema_version": 1,
            "card": CARD,
            "phase": PHASE,
            "decoder": dec_ref,
            "corpus_dir": norm_rel(corpus_dir),
            "files": rows,
            "counts": stats,
            "candidates_passing": len(candidates),
            "selected": {
                "file": selected_name,
                "raw_sha256": sel_row["raw_sha256"],
                "raw_byte_size": sel_row["raw_byte_size"],
                "decoded_sha256": sel_row["decoded_sha256"],
                "decoded_byte_size": sel_row["decoded_byte_size"],
                "block_type": sel_blocks[0]["block_type"],
                "block_id": sel_blocks[0]["id"],
                "text_kind": sel_row["text_kind"],
                "mode": sel_row["mode"],
                "version_base": sel_row["version_base"],
            },
        }
        write_json(contract_rel, contract)
        contract_ref = ctx.ref(contract_rel)

        evidence = {
            "ok": True,
            "marker": "P2_UI_CONVERT",
            "decoder": dec_ref,
            "source_file": ctx.ref(plan["source"]["source_file"]["path"]),
            "decoded_file": decoded_ref,
            "source_contract": contract_ref,
            "corpus": stats | {"candidates_passing": len(candidates), "selected_file": selected_name},
            "selection": {"candidates": [{"file": c[1], "payload_bytes": c[0]} for c in candidates], "block_type": sel_blocks[0]["block_type"], "block_id": sel_blocks[0]["id"]},
            "tokens": sel_blocks,
            "checks": {"decoder_pin": True, "corpus_stats": True, "selection_rule": True, "tokens_match_plan": True},
            "seconds": round(time.time() - started, 2),
            "errors": [],
        }
        core.write_json(ROOT / CONVERT_EVIDENCE_REL, evidence)
        print("UI CONVERT: OK files=%d decoded=%d candidates=%d selected=%s block=%s id=%s tokens=%d payload_bytes=%d sha=%s" % (
            len(files), decoded_count, len(candidates), selected_name, sel_blocks[0]["block_type"], sel_blocks[0]["id"], len(sel_blocks), len(sel_plain), sel_row["decoded_sha256"][:16]))
        return 0
    except GateError as exc:
        print("UI CONVERT: FAIL %s" % exc)
        return 1


# ------------------------------------------------------------- build ---

def verify_convert_evidence(plan, ctx) -> dict:
    if not (ROOT / CONVERT_EVIDENCE_REL).is_file():
        raise GateError("convert evidence missing: " + CONVERT_EVIDENCE_REL)
    ev = read_json(CONVERT_EVIDENCE_REL)
    if not ev.get("ok") or ev.get("marker") != "P2_UI_CONVERT":
        raise GateError("convert evidence not ok")
    for key, ref in (("decoder", ev.get("decoder")), ("source_file", ev.get("source_file")), ("decoded_file", ev.get("decoded_file")), ("source_contract", ev.get("source_contract"))):
        if not isinstance(ref, dict):
            raise GateError("convert evidence missing ref: " + key)
        if ctx.ref(ref["path"]) != ref:
            raise GateError("convert evidence ref mismatch: " + key)
    if ev.get("decoded_file") != dict(plan["converted"]["decoded_file"]):
        raise GateError("decoded_file ref differs from plan")
    corpus = ev.get("corpus", {})
    expected = plan["source"]["corpus_expected"]
    for k in ("files", "decoded", "raw_bytes_total", "payload_bytes_total", "modes", "version_base_counts", "text_kinds"):
        if corpus.get(k) != expected[k]:
            raise GateError("convert evidence corpus[%s] mismatch" % k)
    if corpus.get("candidates_passing") != plan["source"]["selection_expected"]["candidates_passing"]:
        raise GateError("convert evidence selection count mismatch")
    if corpus.get("selected_file") != plan["source"]["selection_expected"]["selected_file"]:
        raise GateError("convert evidence selected file mismatch")
    if ev.get("tokens") != plan["tokens"]:
        raise GateError("convert evidence tokens mismatch")
    contract = read_json(ev["source_contract"]["path"])
    if contract.get("counts") != {k: expected[k] for k in ("files", "decoded", "raw_bytes_total", "payload_bytes_total", "modes", "version_base_counts", "text_kinds")}:
        raise GateError("source contract counts mismatch")
    if len(contract.get("files", [])) != expected["files"]:
        raise GateError("source contract rows mismatch")
    if any(r.get("status") != "decoded" for r in contract.get("files", [])):
        raise GateError("source contract has non-decoded row")
    return ev


def cmd_build() -> int:
    started = time.time()
    try:
        plan = load_plan()
        ctx = UiDiskContext()
        verify_convert_evidence(plan, ctx)
        ui = plan["ue_import"]
        target = ui["ue_target_path"]
        content_dir = ui["content_dir"]
        base = ROOT / content_dir
        existing = sorted(p.name for p in base.glob("*.uasset")) if base.is_dir() else []
        if existing:
            raise GateError("target content dir is not empty: %r" % (existing,))
        rows_json = json.dumps([
            {"Name": r["row_name"], **{k: r[k] for k in ROW_FIELDS}}
            for r in plan["data_table"]["rows"]
        ], ensure_ascii=False, indent=1)
        spec = {
            "plan_id": plan["plan_id"],
            "card": CARD,
            "ue_target_path": target,
            "content_dir": content_dir,
            "allowed_root": ui["allowed_root"],
            "data_table": {
                "asset_name": plan["data_table"]["asset_name"],
                "row_struct": plan["data_table"]["row_struct"],
                "json": rows_json,
            },
            "widget_blueprint": {
                "asset_name": plan["widget_blueprint"]["asset_name"],
                "parent_class": plan["widget_blueprint"]["parent_class"],
            },
            "allow_overwrite_existing_assets": False,
        }
        (ROOT / ui["run_spec"]).parent.mkdir(parents=True, exist_ok=True)
        core.write_json(ROOT / ui["run_spec"], spec)
        run = core.run_ue_script(UE_BUILD_SCRIPT_REL, ui["run_log"], ui["run_stdout"], ui["run_stderr"], timeout=900)
        if run["exit_code"] != 0:
            raise GateError("UE build exited %r" % run["exit_code"])
        out = read_json(ui["run_output"])
        if not out.get("ok") or out.get("marker") != "P2_UI_BUILD_RUN":
            raise GateError("UE build output not ok: %r" % (out.get("errors") or out.get("error")))
        log_text = (ROOT / ui["run_log"]).read_text(encoding="utf-8", errors="replace")
        if "[LingXuJie] P2_UI_BUILD_RUN: OK assets=2" not in log_text:
            raise GateError("UE build marker missing in log")
        if out.get("engine_version") != core.EXPECTED_ENGINE_VERSION:
            raise GateError("engine version mismatch: %r" % (out.get("engine_version"),))
        if out.get("ue_target_path") != target:
            raise GateError("build output target mismatch")
        expected_packages = plan["ue_import"]["expected_packages"]
        assets = out.get("assets", [])
        if len(assets) != len(expected_packages):
            raise GateError("build output asset count %d != %d" % (len(assets), len(expected_packages)))
        by_name = {a.get("asset_name"): a for a in assets}
        norm_assets = []
        for exp in expected_packages:
            a = by_name.get(exp["asset_name"])
            if not a:
                raise GateError("build output missing asset " + exp["asset_name"])
            if a.get("asset_class") != exp["asset_class"] or a.get("package_name") != exp["package_name"]:
                raise GateError("build output asset mismatch: %r vs %r" % (a, exp))
            norm = {k: str(a.get(k, "")) for k in ("asset_name", "asset_class", "object_path", "package_name")}
            if exp["asset_class"] == "WidgetBlueprint":
                norm["generated_class"] = str(a.get("generated_class", ""))
            norm_assets.append(norm)
        dt_out = out.get("data_table", {})
        expected_rows = sorted(r["row_name"] for r in plan["data_table"]["rows"])
        if sorted(dt_out.get("row_names", [])) != expected_rows or dt_out.get("row_count") != len(expected_rows) or not dt_out.get("filled"):
            raise GateError("build output data_table mismatch: %r" % (dt_out,))
        wbp_out = out.get("widget_blueprint", {})
        if wbp_out.get("generated_class") != plan["widget_blueprint"]["expected_generated_class"]:
            raise GateError("build output generated_class mismatch: %r" % (wbp_out.get("generated_class"),))
        if wbp_out.get("parent_class") not in ("", plan["widget_blueprint"]["parent_class"]):
            raise GateError("build output parent_class mismatch: %r" % (wbp_out.get("parent_class"),))
        names = ctx.content_dir_files(content_dir)
        expected_uasset = sorted(exp["asset_name"] + ".uasset" for exp in expected_packages)
        if names != expected_uasset:
            raise GateError("content dir uasset files mismatch: %r != %r" % (names, expected_uasset))
        import_section = {
            "script": ctx.ref(UE_BUILD_SCRIPT_REL),
            "spec": ctx.ref(ui["run_spec"]),
            "output": ctx.ref(ui["run_output"]),
            "run": {
                "exit_code": run["exit_code"],
                "seconds": run["seconds"],
                "log": ctx.ref(ui["run_log"]),
                "stdout": ctx.ref(ui["run_stdout"]),
                "stderr": ctx.ref(ui["run_stderr"]),
            },
            "marker": "P2_UI_BUILD_RUN",
            "engine_version": out["engine_version"],
            "ue_target_path": target,
            "content_dir": content_dir,
            "assets": norm_assets,
            "data_table": {
                "asset_name": str(dt_out.get("asset_name", "")),
                "object_path": str(dt_out.get("object_path", "")),
                "row_names": list(dt_out.get("row_names", [])),
                "row_count": int(dt_out.get("row_count", 0)),
                "filled": bool(dt_out.get("filled")),
            },
            "widget_blueprint": {
                "asset_name": str(wbp_out.get("asset_name", "")),
                "object_path": str(wbp_out.get("object_path", "")),
                "generated_class": str(wbp_out.get("generated_class", "")),
                "generated_class_path": str(wbp_out.get("generated_class_path", "")),
                "parent_class": str(wbp_out.get("parent_class", "")),
            },
            "content_dir_files": [ctx.ref(content_dir + "/" + n) for n in names],
            "counts": {"data_table": 1, "widget_blueprint": 1, "total_packages": len(names)},
        }
        evidence = {"ok": True, "marker": "P2_UI_BUILD_EVIDENCE", "import": import_section, "seconds": round(time.time() - started, 2), "errors": []}
        core.write_json(ROOT / IMPORT_EVIDENCE_REL, evidence)
        print("UI BUILD: OK packages=%d rows=%d generated_class=%s seconds=%.1f" % (len(names), dt_out.get("row_count", 0), wbp_out.get("generated_class", ""), time.time() - started))
        return 0
    except GateError as exc:
        print("UI BUILD: FAIL %s" % exc)
        return 1


# ------------------------------------------------------------- readback ---

def expected_exported_rows(plan) -> list:
    rows = []
    for r in plan["data_table"]["rows"]:
        row = {"Name": r["row_name"]}
        for k in ROW_FIELDS:
            row[k] = r[k]
        rows.append(row)
    rows.sort(key=lambda r: r["Name"])
    return rows


def normalize_exported_row(row) -> dict:
    out = {}
    for k in ("Name",) + ROW_FIELDS:
        v = row.get(k, "")
        out[k] = "" if v is None else str(v)
    return out


def normalize_widget_rows(widgets) -> list:
    out = []
    for w in widgets or []:
        out.append({k: str(w.get(k, "")) for k in ("name", "class", "parent", "text")})
    return out


def compare_readback(plan, out) -> dict:
    rb = plan["readback"]
    dt = out.get("data_table", {})
    wbp = out.get("widget_blueprint", {})
    tree = out.get("static_tree", {})
    errors = []
    expected_names = sorted(r["row_name"] for r in plan["data_table"]["rows"])
    if sorted(dt.get("row_names", [])) != expected_names:
        errors.append("row names mismatch: %r" % (dt.get("row_names", []),))
    if dt.get("row_count") != rb["expected_row_count"]:
        errors.append("row count %r != %r" % (dt.get("row_count"), rb["expected_row_count"]))
    if not dt.get("export_ok"):
        errors.append("DataTable export not ok")
    exported = sorted((normalize_exported_row(r) for r in dt.get("rows", [])), key=lambda r: r["Name"])
    expected_rows = expected_exported_rows(plan)
    rows_match = exported == expected_rows
    if not rows_match:
        errors.append("exported rows mismatch: %r" % (exported,))
    row_struct_match = dt.get("row_struct") == plan["data_table"]["row_struct"]
    if not row_struct_match:
        errors.append("row struct %r != %r" % (dt.get("row_struct"), plan["data_table"]["row_struct"]))
    if not wbp.get("is_widget_blueprint"):
        errors.append("asset is not a WidgetBlueprint")
    wbp_match = (wbp.get("is_widget_blueprint") is True and wbp.get("generated_class") == plan["widget_blueprint"]["expected_generated_class"] and wbp.get("parent_class") == plan["widget_blueprint"]["parent_class"])
    if not wbp_match:
        errors.append("widget blueprint mismatch: %r" % (wbp,))
    widgets = normalize_widget_rows(tree.get("widgets"))
    expected_widgets = normalize_widget_rows(rb["expected_widgets"])
    tree_match = (tree.get("has_widget_tree") is True and tree.get("root_widget") == rb["expected_root_widget"] and tree.get("root_class") == rb["expected_root_class"] and tree.get("widget_count") == rb["expected_widget_count"] and tree.get("class_counts") == rb["expected_class_counts"] and widgets == expected_widgets)
    if not tree_match:
        errors.append("static tree mismatch: root=%r/%r count=%r classes=%r widgets=%r" % (tree.get("root_widget"), tree.get("root_class"), tree.get("widget_count"), tree.get("class_counts"), widgets))
    reg = out.get("registry_assets", [])
    reg_ok = sorted((str(a.get("asset_name")), str(a.get("asset_class"))) for a in reg) == sorted((r["asset_name"], r["asset_class"]) for r in plan["ue_import"]["expected_packages"])
    if not reg_ok:
        errors.append("registry assets mismatch: %r" % (reg,))
    return {
        "ok": not errors,
        "errors": errors,
        "data_table": {"row_struct": str(dt.get("row_struct", "")), "row_names": list(dt.get("row_names", [])), "row_count": int(dt.get("row_count", 0)), "export_ok": bool(dt.get("export_ok"))},
        "exported_rows": exported,
        "widget_blueprint": {"is_widget_blueprint": bool(wbp.get("is_widget_blueprint")), "generated_class": str(wbp.get("generated_class", "")), "generated_class_path": str(wbp.get("generated_class_path", "")), "parent_class": str(wbp.get("parent_class", ""))},
        "static_tree": {"has_widget_tree": bool(tree.get("has_widget_tree")), "widget_class": str(tree.get("widget_class", "")), "root_widget": str(tree.get("root_widget", "")), "root_class": str(tree.get("root_class", "")), "widget_count": int(tree.get("widget_count", 0)), "class_counts": tree.get("class_counts", {}), "widgets": widgets},
        "registry_assets": [{"asset_name": str(a.get("asset_name", "")), "asset_class": str(a.get("asset_class", "")), "package_name": str(a.get("package_name", ""))} for a in reg],
        "checks": {"rows_match": rows_match, "row_names_match": sorted(dt.get("row_names", [])) == expected_names, "row_struct_match": row_struct_match, "widget_blueprint_match": wbp_match, "static_tree_match": tree_match, "registry_match": reg_ok},
    }


def cmd_readback() -> int:
    try:
        plan = load_plan()
        ctx = UiDiskContext()
        if not (ROOT / IMPORT_EVIDENCE_REL).is_file():
            raise GateError("import evidence missing: " + IMPORT_EVIDENCE_REL)
        imp_ev = read_json(IMPORT_EVIDENCE_REL)
        if not imp_ev.get("ok") or imp_ev.get("marker") != "P2_UI_BUILD_EVIDENCE":
            raise GateError("import evidence not ok")
        imp_sec = imp_ev.get("import", {})
        if ctx.ref(imp_sec["output"]["path"]) != imp_sec["output"]:
            raise GateError("import output ref mismatch")
        for fref in imp_sec.get("content_dir_files", []):
            if ctx.ref(fref["path"]) != fref:
                raise GateError("content uasset ref mismatch: " + fref.get("path", "?"))
        rb = plan["readback"]
        ui = plan["ue_import"]
        spec = {
            "plan_id": plan["plan_id"],
            "card": CARD,
            "ue_target_path": ui["ue_target_path"],
            "allowed_root": ui["allowed_root"],
            "data_table": {"asset_name": plan["data_table"]["asset_name"], "row_struct": plan["data_table"]["row_struct"]},
            "widget_blueprint": {"asset_name": plan["widget_blueprint"]["asset_name"], "expected_generated_class": plan["widget_blueprint"]["expected_generated_class"], "parent_class": plan["widget_blueprint"]["parent_class"]},
            "marker": rb["marker"],
        }
        (ROOT / rb["input"]).parent.mkdir(parents=True, exist_ok=True)
        core.write_json(ROOT / rb["input"], spec)
        run = core.run_ue_script(UE_READBACK_SCRIPT_REL, rb["run_log"], rb["run_stdout"], rb["run_stderr"], timeout=900)
        if run["exit_code"] != 0:
            raise GateError("UE readback exited %r" % run["exit_code"])
        out = read_json(rb["output"])
        if not out.get("ok") or out.get("marker") != "P2_UI_READBACK_RUN":
            raise GateError("UE readback output not ok: %r" % (out.get("errors") or out.get("error")))
        log_text = (ROOT / rb["run_log"]).read_text(encoding="utf-8", errors="replace")
        if "[LingXuJie] P2_UI_READBACK_RUN: OK" not in log_text:
            raise GateError("UE readback marker missing in log")
        if out.get("engine_version") != core.EXPECTED_ENGINE_VERSION:
            raise GateError("engine version mismatch: %r" % (out.get("engine_version"),))
        if out.get("read_only") is not True or out.get("save_api_called") is not False or out.get("build_api_called") is not False:
            raise GateError("readback script violated read-only contract")
        cmp = compare_readback(plan, out)
        if not cmp["ok"]:
            raise GateError("readback compare failed: " + "; ".join(cmp["errors"]))
        readback_section = {
            "script": ctx.ref(UE_READBACK_SCRIPT_REL),
            "spec": ctx.ref(rb["input"]),
            "output": ctx.ref(rb["output"]),
            "run": {
                "exit_code": run["exit_code"],
                "seconds": run["seconds"],
                "log": ctx.ref(rb["run_log"]),
                "stdout": ctx.ref(rb["run_stdout"]),
                "stderr": ctx.ref(rb["run_stderr"]),
            },
            "marker": "P2_UI_READBACK_RUN",
            "engine_version": out["engine_version"],
            "registry_assets": cmp["registry_assets"],
            "data_table": cmp["data_table"],
            "exported_rows": cmp["exported_rows"],
            "widget_blueprint": cmp["widget_blueprint"],
            "static_tree": cmp["static_tree"],
            "checks": cmp["checks"],
        }
        evidence = {"ok": True, "marker": "P2_UI_READBACK_EVIDENCE", "readback": readback_section, "seconds": round(time.time() - started_readback(), 2), "errors": []}
        core.write_json(ROOT / READBACK_EVIDENCE_REL, evidence)
        st = readback_section["static_tree"]
        print("UI READBACK: OK rows=%d widgets=%d root=%s class=%s exported_rows_match=%s generated_class=%s" % (readback_section["data_table"]["row_count"], st["widget_count"], st["root_widget"], st["root_class"], readback_section["checks"]["rows_match"], readback_section["widget_blueprint"]["generated_class"]))
        return 0
    except GateError as exc:
        print("UI READBACK: FAIL %s" % exc)
        return 2


_RB_STARTED = [0.0]


def started_readback() -> float:
    if not _RB_STARTED[0]:
        _RB_STARTED[0] = time.time()
    return _RB_STARTED[0]


# ------------------------------------------------------------- assemble / audit ---

def baseline_groups(plan, ctx) -> list:
    groups = []
    for group, base, mode, pattern in BASELINE_SPECS:
        names = ctx.baseline_names(group, base, mode, pattern)
        groups.append({
            "group": group,
            "expected_count": plan["baseline_expected"][group],
            "files": [ctx.ref(n) for n in names],
        })
    return groups


def _verify_ref(ref, ctx, issues, label):
    if not isinstance(ref, dict) or not isinstance(ref.get("path"), str):
        issues.append("%s: malformed file_ref" % label)
        return
    if not ctx.is_file(ref["path"]):
        issues.append("%s: missing on disk: %s" % (label, ref["path"]))
        return
    if ctx.sha(ref["path"]) != ref.get("sha256"):
        issues.append("%s: sha mismatch on disk: %s" % (label, ref["path"]))
    if ctx.size(ref["path"]) != ref.get("byte_size"):
        issues.append("%s: byte_size mismatch on disk: %s" % (label, ref["path"]))


def audit_ledger(ledger, ctx, plan=None) -> list:
    issues = []
    if not isinstance(ledger, dict):
        return ["ledger is not an object"]

    # schema
    ledger_schema = read_json(SCHEMA_REL)
    for e in core.validate_schema(ledger, ledger_schema):
        issues.append("ledger schema: " + e)
    for e in plan_schema_check(read_json(PLAN_REL)):
        issues.append(e)
    plan_doc = read_json(PLAN_REL) if plan is None else plan
    if not isinstance(plan_doc, dict):
        return issues + ["plan is not an object"]

    # pins
    for key, rel in (("plan", PLAN_REL), ("plan_schema", PLAN_SCHEMA_REL), ("ledger_schema", SCHEMA_REL)):
        ref = ledger.get(key)
        if not isinstance(ref, dict) or ref.get("path") != rel:
            issues.append("%s: path must be %s" % (key, rel))
        else:
            _verify_ref(ref, ctx, issues, key)
    tool_ref = ledger.get("tool")
    if not isinstance(tool_ref, dict) or tool_ref.get("path") != "Tools/original_import/p2_ui.py":
        issues.append("tool: path must be Tools/original_import/p2_ui.py")
    else:
        _verify_ref(tool_ref, ctx, issues, "tool")

    # identity / policy
    for key, expected in (("schema_version", 1), ("ledger_id", "p2-ui-panel-sample-v1"), ("phase", PHASE), ("card", CARD), ("scope", "p2_ui_panel_sample"), ("panel_id", plan_doc.get("panel_id")), ("verdict", "pass")):
        if ledger.get(key) != expected:
            issues.append("%s != %r (got %r)" % (key, expected, ledger.get(key)))
    policy = ledger.get("policy")
    if not isinstance(policy, dict):
        issues.append("policy missing")
        policy = {}
    for k, v in plan_doc.get("policy", {}).items():
        if policy.get(k) != v:
            issues.append("policy[%s] != %r (got %r)" % (k, v, policy.get(k)))
    for bad in ("staging_only", "headless", "byte_for_byte", "require_real_umg", "build_with_official_umg", "no_self_made_widgets"):
        if policy.get(bad) is not True:
            issues.append("policy[%s] must be true" % bad)
    for bad in ("formal_import_admitted", "import_materials", "import_textures", "allow_candidate_only", "allow_overwrite_existing_assets", "visible_window"):
        if policy.get(bad) is not False:
            issues.append("policy[%s] must be false" % bad)
    for bad in ("runtime_claims", "semantic_claims", "placeholder_refs"):
        if policy.get(bad) != 0:
            issues.append("policy[%s] must be 0" % bad)

    # source
    src = ledger.get("source", {}) if isinstance(ledger.get("source"), dict) else {}
    p_src = plan_doc.get("source", {})
    for key, expected_path in (
        ("decoder", p_src.get("decoder", {}).get("path")),
        ("source_file", p_src.get("source_file", {}).get("path")),
        ("decoded_file", plan_doc.get("converted", {}).get("decoded_file", {}).get("path")),
        ("source_contract", plan_doc.get("converted", {}).get("source_contract")),
    ):
        ref = src.get(key)
        if not isinstance(ref, dict) or ref.get("path") != expected_path:
            issues.append("source[%s] path mismatch" % key)
        else:
            _verify_ref(ref, ctx, issues, "source[%s]" % key)
    if src.get("decoder") != dict(p_src.get("decoder", {})):
        issues.append("source.decoder differs from plan pin")
    if src.get("decoded_file") != dict(plan_doc.get("converted", {}).get("decoded_file", {})):
        issues.append("source.decoded_file differs from plan pin")
    corpus = src.get("corpus", {}) if isinstance(src.get("corpus"), dict) else {}
    expected_stats = p_src.get("corpus_expected", {})
    for k, v in expected_stats.items():
        if corpus.get(k) != v:
            issues.append("source.corpus[%s] != %r (got %r)" % (k, v, corpus.get(k)))
    sel_exp = p_src.get("selection_expected", {})
    if corpus.get("candidates_passing") != sel_exp.get("candidates_passing"):
        issues.append("source.corpus.candidates_passing mismatch")
    if corpus.get("selected_file") != sel_exp.get("selected_file"):
        issues.append("source.corpus.selected_file mismatch")
    if corpus.get("files") != expected_stats.get("files") or corpus.get("decoded") != expected_stats.get("decoded"):
        issues.append("source.corpus files/decoded mismatch")
    if isinstance(src.get("source_contract"), dict) and ctx.is_file(src["source_contract"].get("path", "")):
        try:
            contract = read_json(src["source_contract"]["path"])
            if contract.get("cards") is not None:
                pass
            if contract.get("counts", {}).get("files") != expected_stats.get("files") or contract.get("counts", {}).get("decoded") != expected_stats.get("decoded"):
                issues.append("source_contract counts mismatch")
            if contract.get("candidates_passing") != sel_exp.get("candidates_passing"):
                issues.append("source_contract candidates mismatch")
            if len(contract.get("files", [])) != expected_stats.get("files"):
                issues.append("source_contract rows mismatch")
            if any(r.get("status") != "decoded" for r in contract.get("files", []) if isinstance(r, dict)):
                issues.append("source_contract has non-decoded rows")
        except Exception as exc:  # malformed evidence is a failure, not a crash
            issues.append("source_contract unreadable: %r" % (exc,))

    # tokens / mapping / data table / widget blueprint
    if ledger.get("tokens") != plan_doc.get("tokens"):
        issues.append("tokens differ from plan")
    if ledger.get("mapping") != plan_doc.get("mapping"):
        issues.append("mapping differs from plan")
    for item in plan_doc.get("mapping", []):
        if item.get("evidence") != "presentation_mapping_hypothesis_only":
            issues.append("mapping evidence grade changed: %r" % (item,))
    if ledger.get("data_table") != plan_doc.get("data_table"):
        issues.append("data_table differs from plan")
    if ledger.get("widget_blueprint") != plan_doc.get("widget_blueprint"):
        issues.append("widget_blueprint differs from plan")

    # import section
    imp = ledger.get("import", {}) if isinstance(ledger.get("import"), dict) else {}
    ui = plan_doc.get("ue_import", {})
    for key in ("script", "spec", "output"):
        ref = imp.get(key)
        if not isinstance(ref, dict):
            issues.append("import.%s missing" % key)
        else:
            _verify_ref(ref, ctx, issues, "import.%s" % key)
    if isinstance(imp.get("script"), dict) and imp["script"].get("path") != UE_BUILD_SCRIPT_REL:
        issues.append("import.script path mismatch")
    if imp.get("marker") != ui.get("marker"):
        issues.append("import.marker mismatch")
    if imp.get("engine_version") != core.EXPECTED_ENGINE_VERSION:
        issues.append("import.engine_version mismatch")
    if imp.get("ue_target_path") != ui.get("ue_target_path"):
        issues.append("import.ue_target_path mismatch")
    if imp.get("content_dir") != ui.get("content_dir"):
        issues.append("import.content_dir mismatch")
    run = imp.get("run", {}) if isinstance(imp.get("run"), dict) else {}
    if run.get("exit_code") != 0:
        issues.append("import.run.exit_code != 0")
    for key in ("log", "stdout", "stderr"):
        ref = run.get(key)
        if not isinstance(ref, dict):
            issues.append("import.run.%s missing" % key)
        else:
            _verify_ref(ref, ctx, issues, "import.run.%s" % key)
    if isinstance(run.get("log"), dict) and ctx.is_file(run["log"].get("path", "")):
        if "[LingXuJie] %s: OK assets=2" % ui.get("marker") not in ctx.read_text(run["log"]["path"]) if hasattr(ctx, "read_text") else False:
            pass
    assets = imp.get("assets", [])
    expected_pkgs = ui.get("expected_packages", [])
    if len(assets) != len(expected_pkgs):
        issues.append("import.assets count %d != %d" % (len(assets), len(expected_pkgs)))
    for exp in expected_pkgs:
        match = [a for a in assets if isinstance(a, dict) and a.get("asset_name") == exp["asset_name"]]
        if len(match) != 1:
            issues.append("import.assets missing/duplicate: " + exp["asset_name"])
            continue
        a = match[0]
        if a.get("asset_class") != exp["asset_class"] or a.get("package_name") != exp["package_name"]:
            issues.append("import.asset mismatch: " + exp["asset_name"])
        if exp["asset_class"] == "WidgetBlueprint" and a.get("generated_class") != plan_doc.get("widget_blueprint", {}).get("expected_generated_class"):
            issues.append("import.asset generated_class mismatch")
        if not str(a.get("object_path", "")).startswith(exp["package_name"] + "."):
            issues.append("import.asset object_path outside package: " + exp["asset_name"])
    dt_imp = imp.get("data_table", {}) if isinstance(imp.get("data_table"), dict) else {}
    if dt_imp.get("asset_name") != plan_doc.get("data_table", {}).get("asset_name"):
        issues.append("import.data_table.asset_name mismatch")
    if dt_imp.get("filled") is not True:
        issues.append("import.data_table.filled != true")
    if dt_imp.get("row_count") != len(plan_doc.get("data_table", {}).get("rows", [])):
        issues.append("import.data_table.row_count mismatch")
    if sorted(dt_imp.get("row_names", [])) != sorted(r["row_name"] for r in plan_doc.get("data_table", {}).get("rows", [])):
        issues.append("import.data_table.row_names mismatch")
    wbp_imp = imp.get("widget_blueprint", {}) if isinstance(imp.get("widget_blueprint"), dict) else {}
    if wbp_imp.get("asset_name") != plan_doc.get("widget_blueprint", {}).get("asset_name"):
        issues.append("import.widget_blueprint.asset_name mismatch")
    if wbp_imp.get("generated_class") != plan_doc.get("widget_blueprint", {}).get("expected_generated_class"):
        issues.append("import.widget_blueprint.generated_class mismatch")
    content_dir = ui.get("content_dir", "")
    names = ctx.content_dir_files(content_dir) if content_dir else []
    expected_uasset = sorted(exp["asset_name"] + ".uasset" for exp in expected_pkgs)
    if names != expected_uasset:
        issues.append("content_dir uasset files mismatch: %r != %r" % (names, expected_uasset))
    files_refs = imp.get("content_dir_files", [])
    if sorted(f.get("path") for f in files_refs if isinstance(f, dict)) != sorted(content_dir + "/" + n for n in expected_uasset):
        issues.append("import.content_dir_files path list mismatch")
    for fref in files_refs:
        _verify_ref(fref, ctx, issues, "import.content_dir_files")
    counts = imp.get("counts", {}) if isinstance(imp.get("counts"), dict) else {}
    if counts.get("total_packages") != len(expected_pkgs) or counts.get("data_table") != 1 or counts.get("widget_blueprint") != 1:
        issues.append("import.counts mismatch: %r" % (counts,))
    if counts.get("total_packages", 99) > policy.get("max_generated_asset_packages", 0) or len(expected_pkgs) > 12:
        issues.append("generated package cap exceeded")

    # readback section
    rbk = ledger.get("readback", {}) if isinstance(ledger.get("readback"), dict) else {}
    rb = plan_doc.get("readback", {})
    for key in ("script", "spec", "output"):
        ref = rbk.get(key)
        if not isinstance(ref, dict):
            issues.append("readback.%s missing" % key)
        else:
            _verify_ref(ref, ctx, issues, "readback.%s" % key)
    if isinstance(rbk.get("script"), dict) and rbk["script"].get("path") != UE_READBACK_SCRIPT_REL:
        issues.append("readback.script path mismatch")
    if rbk.get("marker") != rb.get("marker"):
        issues.append("readback.marker mismatch")
    if rbk.get("engine_version") != core.EXPECTED_ENGINE_VERSION:
        issues.append("readback.engine_version mismatch")
    rrun = rbk.get("run", {}) if isinstance(rbk.get("run"), dict) else {}
    if rrun.get("exit_code") != 0:
        issues.append("readback.run.exit_code != 0")
    for key in ("log", "stdout", "stderr"):
        ref = rrun.get(key)
        if not isinstance(ref, dict):
            issues.append("readback.run.%s missing" % key)
        else:
            _verify_ref(ref, ctx, issues, "readback.run.%s" % key)
    reg = rbk.get("registry_assets", [])
    reg_pairs = sorted((a.get("asset_name"), a.get("asset_class")) for a in reg if isinstance(a, dict))
    exp_pairs = sorted((p["asset_name"], p["asset_class"]) for p in expected_pkgs)
    if reg_pairs != exp_pairs:
        issues.append("readback.registry_assets mismatch")
    rdt = rbk.get("data_table", {}) if isinstance(rbk.get("data_table"), dict) else {}
    if rdt.get("row_struct") != plan_doc.get("data_table", {}).get("row_struct"):
        issues.append("readback.data_table.row_struct mismatch")
    if rdt.get("export_ok") is not True:
        issues.append("readback.data_table.export_ok != true")
    if sorted(rdt.get("row_names", [])) != sorted(r["row_name"] for r in plan_doc.get("data_table", {}).get("rows", [])):
        issues.append("readback.data_table.row_names mismatch")
    if rdt.get("row_count") != rb.get("expected_row_count"):
        issues.append("readback.data_table.row_count mismatch")
    exported = rbk.get("exported_rows", [])
    expected_rows = expected_exported_rows(plan_doc)
    if sorted(json.dumps(normalize_exported_row(r), sort_keys=True) for r in exported if isinstance(r, dict)) != sorted(json.dumps(r, sort_keys=True) for r in expected_rows):
        issues.append("readback.exported_rows mismatch")
    rwbp = rbk.get("widget_blueprint", {}) if isinstance(rbk.get("widget_blueprint"), dict) else {}
    if rwbp.get("is_widget_blueprint") is not True:
        issues.append("readback.widget_blueprint.is_widget_blueprint != true")
    if rwbp.get("generated_class") != plan_doc.get("widget_blueprint", {}).get("expected_generated_class"):
        issues.append("readback.widget_blueprint.generated_class mismatch")
    if rwbp.get("parent_class") != plan_doc.get("widget_blueprint", {}).get("parent_class"):
        issues.append("readback.widget_blueprint.parent_class mismatch")
    st = rbk.get("static_tree", {}) if isinstance(rbk.get("static_tree"), dict) else {}
    if st.get("has_widget_tree") is not True:
        issues.append("readback.static_tree.has_widget_tree != true")
    if st.get("root_widget") != rb.get("expected_root_widget"):
        issues.append("readback.static_tree.root_widget mismatch")
    if st.get("root_class") != rb.get("expected_root_class"):
        issues.append("readback.static_tree.root_class mismatch")
    if st.get("widget_count") != rb.get("expected_widget_count"):
        issues.append("readback.static_tree.widget_count mismatch")
    if st.get("class_counts") != rb.get("expected_class_counts"):
        issues.append("readback.static_tree.class_counts mismatch")
    if normalize_widget_rows(st.get("widgets")) != normalize_widget_rows(rb.get("expected_widgets")):
        issues.append("readback.static_tree.widgets mismatch")
    checks = rbk.get("checks", {}) if isinstance(rbk.get("checks"), dict) else {}
    for key in ("rows_match", "row_names_match", "row_struct_match", "widget_blueprint_match", "static_tree_match", "registry_match"):
        if checks.get(key) is not True:
            issues.append("readback.checks.%s != true" % key)

    # evidence files
    ev = ledger.get("evidence", {}) if isinstance(ledger.get("evidence"), dict) else {}
    for key, expected_rel, expected_marker, payload_key in (
        ("convert", CONVERT_EVIDENCE_REL, "P2_UI_CONVERT", None),
        ("import", IMPORT_EVIDENCE_REL, "P2_UI_BUILD_EVIDENCE", "import"),
        ("readback", READBACK_EVIDENCE_REL, "P2_UI_READBACK_EVIDENCE", "readback"),
    ):
        eref = ev.get(key)
        if not isinstance(eref, dict) or eref.get("path") != expected_rel:
            issues.append("evidence.%s path mismatch" % key)
            continue
        _verify_ref(eref, ctx, issues, "evidence.%s" % key)
        if ctx.is_file(expected_rel):
            try:
                edoc = read_json(expected_rel)
            except Exception as exc:
                issues.append("evidence.%s unreadable: %r" % (key, exc))
                continue
            if edoc.get("ok") is not True or edoc.get("marker") != expected_marker:
                issues.append("evidence.%s not ok" % key)
            if key == "convert":
                if edoc.get("tokens") != ledger.get("tokens"):
                    issues.append("evidence.convert tokens differ from ledger")
                if edoc.get("decoded_file") != src.get("decoded_file"):
                    issues.append("evidence.convert decoded_file differs from ledger")
                if edoc.get("source_contract") != src.get("source_contract"):
                    issues.append("evidence.convert source_contract differs from ledger")
            else:
                if edoc.get(payload_key) != ledger.get(payload_key):
                    issues.append("evidence.%s payload differs from ledger" % key)

    # baseline immutables
    base = ledger.get("baseline", {}) if isinstance(ledger.get("baseline"), dict) else {}
    groups = base.get("groups", [])
    seen = set()
    for g in groups:
        if not isinstance(g, dict):
            issues.append("baseline group malformed")
            continue
        gname = g.get("group")
        seen.add(gname)
        spec = next((s for s in BASELINE_SPECS if s[0] == gname), None)
        if spec is None:
            issues.append("baseline unknown group: %r" % (gname,))
            continue
        exp_count = plan_doc.get("baseline_expected", {}).get(gname)
        if g.get("expected_count") != exp_count:
            issues.append("baseline[%s].expected_count mismatch" % gname)
        files = g.get("files", [])
        if len(files) != exp_count:
            issues.append("baseline[%s].files count %d != %d" % (gname, len(files), exp_count))
        for fref in files:
            _verify_ref(fref, ctx, issues, "baseline[%s]" % gname)
        actual_names = ctx.baseline_names(gname, spec[1], spec[2], spec[3])
        listed_names = sorted(f.get("path") for f in files if isinstance(f, dict))
        if listed_names != actual_names:
            issues.append("baseline[%s] file list differs from disk" % gname)
    for spec in BASELINE_SPECS:
        if spec[0] not in seen:
            issues.append("baseline group missing: " + spec[0])

    # holdouts / evidence grade
    if ledger.get("holdouts") != plan_doc.get("holdouts"):
        issues.append("holdouts differ from plan")
    holdout_ids = {h.get("id") for h in ledger.get("holdouts", []) if isinstance(h, dict)}
    for required in ("P2_03_layout_semantics_unproven", "P2_03_rendering_unproven", "P2_03_events_unproven", "P2_03_display_text_is_token", "P2_03_widget_mapping_is_presentation"):
        if required not in holdout_ids:
            issues.append("required holdout missing: " + required)
    if ledger.get("evidence_grade") != plan_doc.get("evidence_grade"):
        issues.append("evidence_grade differs from plan")
    if (ledger.get("evidence_grade") or {}).get("layout_font_events_runtime") != "hypothesis_only":
        issues.append("layout_font_events_runtime must stay hypothesis_only")
    return issues


def _short_ref_ok(ref, ctx):
    if not isinstance(ref, dict) or not isinstance(ref.get("path"), str):
        return False
    if not ctx.is_file(ref["path"]):
        return False
    return ctx.sha(ref["path"]) == ref.get("sha256") and ctx.size(ref["path"]) == ref.get("byte_size")


def build_ledger(plan, ctx):
    src = plan["source"]
    ui = plan["ue_import"]
    rb = plan["readback"]
    conv = read_json(CONVERT_EVIDENCE_REL)
    imp_ev = read_json(IMPORT_EVIDENCE_REL)
    rb_ev = read_json(READBACK_EVIDENCE_REL)
    corpus = dict(conv["corpus"])
    ledger = {
        "schema_version": 1,
        "ledger_id": "p2-ui-panel-sample-v1",
        "phase": PHASE,
        "card": CARD,
        "scope": "p2_ui_panel_sample",
        "panel_id": plan["panel_id"],
        "verdict": "pass",
        "plan": ctx.ref(PLAN_REL),
        "plan_schema": ctx.ref(PLAN_SCHEMA_REL),
        "ledger_schema": ctx.ref(SCHEMA_REL),
        "tool": ctx.ref("Tools/original_import/p2_ui.py"),
        "policy": dict(plan["policy"]),
        "source": {
            "decoder": conv["decoder"],
            "source_file": conv["source_file"],
            "decoded_file": conv["decoded_file"],
            "source_contract": conv["source_contract"],
            "corpus": corpus,
        },
        "tokens": conv["tokens"],
        "mapping": plan["mapping"],
        "data_table": plan["data_table"],
        "widget_blueprint": plan["widget_blueprint"],
        "import": imp_ev["import"],
        "readback": rb_ev["readback"],
        "evidence": {
            "convert": ctx.ref(CONVERT_EVIDENCE_REL),
            "import": ctx.ref(IMPORT_EVIDENCE_REL),
            "readback": ctx.ref(READBACK_EVIDENCE_REL),
        },
        "baseline": {"groups": baseline_groups(plan, ctx)},
        "holdouts": plan["holdouts"],
        "evidence_grade": plan["evidence_grade"],
    }
    return ledger


def cmd_assemble() -> int:
    try:
        plan = load_plan()
        ctx = UiDiskContext()
        for rel in (CONVERT_EVIDENCE_REL, IMPORT_EVIDENCE_REL, READBACK_EVIDENCE_REL):
            if not (ROOT / rel).is_file():
                raise GateError("evidence missing: " + rel)
        ledger = build_ledger(plan, ctx)
        issues = audit_ledger(ledger, ctx, plan)
        if issues:
            ledger["verdict"] = "fail"
            write_json(LEDGER_REL, ledger)
            print("UI ASSEMBLE: FAIL issues=%d" % len(issues))
            for item in issues[:15]:
                print("  - " + item)
            return 1
        write_json(LEDGER_REL, ledger)
        print("UI ASSEMBLE: OK ledger=%s verdict=pass packages=2 rows=3 widgets=3" % LEDGER_REL)
        return 0
    except GateError as exc:
        print("UI ASSEMBLE: FAIL %s" % exc)
        return 1


# ------------------------------------------------------------- check / self-test ---

def gate_line(ledger):
    c = ledger.get("source", {}).get("corpus", {})
    p = ledger.get("policy", {})
    return "ORIGINAL_REPLICA_P2_UI: PASS panels=1 source_decode=%d/%d semantic_claims=%d placeholder_refs=%d" % (
        c.get("files", 0), c.get("decoded", 0), p.get("semantic_claims", -1), p.get("placeholder_refs", -1))


def cmd_check() -> int:
    if not (ROOT / LEDGER_REL).is_file():
        print("ORIGINAL_REPLICA_P2_UI: FAIL ledger missing")
        return 1
    ledger = read_json(LEDGER_REL)
    if ledger.get("verdict") != "pass":
        print("ORIGINAL_REPLICA_P2_UI: FAIL verdict=%r" % (ledger.get("verdict"),))
        return 1
    issues = audit_ledger(ledger, UiDiskContext())
    if issues:
        print("ORIGINAL_REPLICA_P2_UI: FAIL issues=%d" % len(issues))
        for item in issues[:15]:
            print("  - " + item)
        return 1
    print(gate_line(ledger))
    return 0


def _mutate(ledger, fn):
    dup = copy.deepcopy(ledger)
    fn(dup)
    return dup


def cmd_self_test() -> int:
    if not (ROOT / LEDGER_REL).is_file():
        print("ORIGINAL_REPLICA_P2_UI: SELF-TEST FAIL ledger missing")
        return 1
    base = read_json(LEDGER_REL)
    ctx = UiDiskContext()
    base_issues = audit_ledger(base, ctx)
    if base_issues:
        print("ORIGINAL_REPLICA_P2_UI: SELF-TEST FAIL base ledger has %d issue(s)" % len(base_issues))
        for item in base_issues[:8]:
            print("  - " + item)
        return 1
    plan_doc = read_json(PLAN_REL)
    tests = []

    def t_drop_widget(l):
        l["readback"]["static_tree"]["widgets"] = l["readback"]["static_tree"]["widgets"][:-1]

    def t_root_name(l):
        l["readback"]["static_tree"]["root_widget"] = "GMOT_NOPE"

    def t_root_class(l):
        l["readback"]["static_tree"]["root_class"] = "Border"

    def t_widget_count(l):
        l["readback"]["static_tree"]["widget_count"] = 2

    def t_class_counts(l):
        l["readback"]["static_tree"]["class_counts"] = {"CanvasPanel": 1, "TextBlock": 2}

    def t_widget_text(l):
        l["readback"]["static_tree"]["widgets"][1]["text"] = "Open Talk"

    def t_widget_parent(l):
        l["readback"]["static_tree"]["widgets"][2]["parent"] = ""

    def t_drop_row(l):
        l["readback"]["exported_rows"] = l["readback"]["exported_rows"][:-1]

    def t_row_display(l):
        l["readback"]["exported_rows"][1]["DisplayText"] = "Open Talk"

    def t_row_grade(l):
        l["readback"]["exported_rows"][1]["EvidenceGrade"] = "runtime_verified"

    def t_row_struct(l):
        l["readback"]["data_table"]["row_struct"] = "LXJOtherRow"

    def t_generated(l):
        l["readback"]["widget_blueprint"]["generated_class"] = "WBP_P2UIPanel"

    def t_parent_class(l):
        l["readback"]["widget_blueprint"]["parent_class"] = "UserWidget"

    def t_is_wbp(l):
        l["readback"]["widget_blueprint"]["is_widget_blueprint"] = False

    def t_no_tree(l):
        l["readback"]["static_tree"]["has_widget_tree"] = False

    def t_formal(l):
        l["policy"]["formal_import_admitted"] = True

    def t_runtime(l):
        l["policy"]["runtime_claims"] = 1
        l["policy"]["runtime_claims"] = 1

    def t_semantic(l):
        l["policy"]["semantic_claims"] = 4

    def t_placeholder(l):
        l["policy"]["placeholder_refs"] = 2

    def t_overwrite(l):
        l["policy"]["allow_overwrite_existing_assets"] = True

    def t_no_headless(l):
        l["policy"]["headless"] = False

    def t_verdict(l):
        l["verdict"] = "fail"

    def t_mapping(l):
        l["mapping"][1]["umg_class"] = "Image"

    def t_mapping_grade(l):
        l["mapping"][1]["evidence"] = "verified_by_decode"

    def t_tokens(l):
        l["tokens"][0]["id"] = "GMOT_NOPE"

    def t_decode_count(l):
        l["source"]["corpus"]["decoded"] = 219

    def t_drop_holdout(l):
        l["holdouts"] = [h for h in l["holdouts"] if h.get("id") != "P2_03_events_unproven"]

    def t_grade(l):
        l["evidence_grade"]["layout_font_events_runtime"] = "verified_by_asset_readback"

    def t_p1_sha(l):
        l["baseline"]["groups"][0]["files"][0]["sha256"] = "0" * 64

    def t_drop_p1(l):
        l["baseline"]["groups"][0]["files"] = l["baseline"]["groups"][0]["files"][:-1]

    def t_baseline_count(l):
        l["baseline"]["groups"][3]["expected_count"] = 9

    def t_drop_import_asset(l):
        l["import"]["assets"] = l["import"]["assets"][:-1]

    def t_import_conflict(l):
        l["import"]["data_table"]["row_names"] = l["import"]["data_table"]["row_names"][:-1]

    def t_asset_generated(l):
        l["import"]["assets"][1]["generated_class"] = "WBP_P2UIPanel"

    def t_content_files(l):
        l["import"]["content_dir_files"] = l["import"]["content_dir_files"][:-1]

    def t_engine(l):
        l["import"]["engine_version"] = "5.8.0"

    def t_plan_sha(l):
        l["plan"]["sha256"] = "f" * 64

    def t_decoded_sha(l):
        l["source"]["decoded_file"]["sha256"] = "e" * 64

    def t_source_sha(l):
        l["source"]["source_file"]["sha256"] = "d" * 64

    def t_evidence_ref(l):
        l["evidence"]["readback"]["sha256"] = "c" * 64

    def t_dup_asset(l):
        l["import"]["assets"] = l["import"]["assets"] + [copy.deepcopy(l["import"]["assets"][0])]

    def t_ui_source(l):
        l["readback"]["checks"]["rows_match"] = False

    mutations = [
        ("drop_widget", t_drop_widget), ("root_name", t_root_name), ("root_class", t_root_class),
        ("widget_count", t_widget_count), ("class_counts", t_class_counts), ("widget_text", t_widget_text),
        ("widget_parent", t_widget_parent), ("drop_row", t_drop_row), ("row_display_text", t_row_display),
        ("row_evidence_grade", t_row_grade), ("row_struct", t_row_struct), ("generated_class", t_generated),
        ("parent_class", t_parent_class), ("not_widget_blueprint", t_is_wbp), ("no_widget_tree", t_no_tree),
        ("formal_import", t_formal), ("runtime_claims", t_runtime), ("semantic_claims", t_semantic),
        ("placeholder_refs", t_placeholder), ("allow_overwrite", t_overwrite), ("headless_false", t_no_headless),
        ("verdict_fail", t_verdict), ("mapping_class", t_mapping), ("mapping_grade", t_mapping_grade),
        ("tokens", t_tokens), ("decoded_count", t_decode_count), ("drop_holdout", t_drop_holdout),
        ("evidence_grade", t_grade), ("p1_sha", t_p1_sha), ("drop_p1_file", t_drop_p1),
        ("baseline_count", t_baseline_count), ("drop_import_asset", t_drop_import_asset),
        ("row_names_lost", t_import_conflict), ("asset_generated_class", t_asset_generated),
        ("content_files", t_content_files), ("engine_version", t_engine), ("plan_sha", t_plan_sha),
        ("decoded_sha", t_decoded_sha), ("source_sha", t_source_sha), ("evidence_ref", t_evidence_ref),
        ("duplicate_asset", t_dup_asset), ("readback_check_false", t_ui_source),
    ]
    accepted = []
    for name, fn in mutations:
        mutated = _mutate(base, fn)
        if not audit_ledger(mutated, ctx):
            accepted.append(name)

    # context swaps: mutation files on disk (audit must notice sha drift against pinned refs)
    plan_path = norm_rel(PLAN_REL)
    decoded_path = plan_doc["converted"]["decoded_file"]["path"]
    source_path = plan_doc["source"]["source_file"]["path"]
    extra_content = UiDiskContext(extra_content_files=["Extra.uasset"])
    extra_baseline = UiDiskContext(extra_baseline_names={"p1": ["Content/OriginalClient/P1/extra.uasset"]})
    ctx_tests = [
        ("ctx_plan_changed", UiDiskContext(sha_overrides={plan_path: "a" * 64})),
        ("ctx_decoded_changed", UiDiskContext(sha_overrides={decoded_path: "b" * 64})),
        ("ctx_source_changed", UiDiskContext(sha_overrides={source_path: "c" * 64})),
        ("ctx_extra_uasset", extra_content),
        ("ctx_extra_baseline", extra_baseline),
    ]
    for name, tctx in ctx_tests:
        if not audit_ledger(base, tctx):
            accepted.append(name)

    rejected = len(mutations) + len(ctx_tests) - len(accepted)
    if accepted:
        print("ORIGINAL_REPLICA_P2_UI: SELF-TEST FAIL %d false promotion(s) accepted: %s" % (len(accepted), ", ".join(accepted)))
        return 1
    print("ORIGINAL_REPLICA_P2_UI: SELF-TEST %d false promotions rejected" % rejected)
    return 0


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 1 or argv[0] not in ("--convert", "--build", "--readback", "--assemble", "--check", "--self-test"):
        print("usage: py Tools/original_import/p2_ui.py --convert|--build|--readback|--assemble|--check|--self-test")
        return 64
    return {"--convert": cmd_convert, "--build": cmd_build, "--readback": cmd_readback, "--assemble": cmd_assemble, "--check": cmd_check, "--self-test": cmd_self_test}[argv[0]]()


if __name__ == "__main__":
    sys.exit(main())
