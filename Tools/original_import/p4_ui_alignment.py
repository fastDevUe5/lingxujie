#!/usr/bin/env python3
"""LXJ-723 (P4-03): original-client login / select / creation UI alignment ledger and gate.

What this gate proves (and what it cannot):
  * The ledger row set equals the row set derived from the FIXED sources of each panel
    (layout JSON dumps derived from CN2025 interface scripts, the decoded CharMakeNewDlg
    script, and — since LXJ-725 — ServerListDlg.bin / NumberPad.bin).  Missing rows, extra
    rows and duplicate rows are all hard failures.
  * Every ledger 'fixed' value equals the source value (numeric compare, 1e-6).
  * Every row in a geometry-bearing status carries an impl_rect that matches 'fixed'
    (auto-size source rects with w==0/h==0 compare only x/y and require a positive
    implementation size).  'deviation_registered' rows may carry their real (or null)
    implementation rect and must name where the deviation is registered.
  * Every row names one or more verbatim implementation literals (C++ source, whitespace
    normalised) that exist in the file it names.  If a literal is a call whose last four
    arguments are numeric, those numbers must equal the implementation rect exactly.
  * Every source text must equal the ledger text and the implementation must contain the
    matching 'impl_text' literal (e.g. TEXT("\u8fde\u63a5")).
  * Source files are pinned by sha256 recorded in the ledger.

Blind spots (stated, not hidden):
  * Variable-argument calls (RowY[Row], SlotY[Index], GaugeY[Gauge], Top, ...) are checked
    by literal presence only; the binding of an index to a concrete row is reviewed by a
    human and pinned by the array literal listed next to the call.
  * This is a static source-vs-implementation check.  It does not render pixels and does
    not replace the PIE runtime readback (LXJ-722, p4_panel_evidence.py).
  * LXJ-725 (2026-12-30): ServerListDlg.bin and NumberPad.bin are now decoded from the
    fixed CN2025 payload (Assets/UI/login_ui/server_list_layout.json /
    second_password_layout.json), so the server list and the second-password pad no longer
    carry 'screenshot_derived' rows.  The 2026 owner screenshots remain only a geometry
    cross-check; the keypad-label order conflict is recorded as a blind spot in the ledger.
  * LXJ-724 owner ruling 2026-12-30: the CN2025 fixed payload is the single baseline for
    the login dialog (Assets/UI/char_login/char_login_layout.json, from IDDlg.bin).  The
    2026 install reference (login_ui_layout.json, IDDlg_N3.bin) supplies only the controls
    that do not exist in the CN2025 dialog script (top buttons 游戏官网/账号注册, 保存账号
    checkbox); its conflicting dialog/label/editbox values are never a baseline.

Usage:
  py Tools/original_import/p4_ui_alignment.py --check
  py Tools/original_import/p4_ui_alignment.py --check --strict
  py Tools/original_import/p4_ui_alignment.py --self-test
  py Tools/original_import/p4_ui_alignment.py --inventory Saved/scratch/p4_ui_inventory.json
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER_REL = "Assets/OriginalClient/manifests/p4-ui-alignment.json"

LOGIN_J = "Assets/UI/login_ui/login_ui_layout.json"
LOGIN_CN_J = "Assets/UI/char_login/char_login_layout.json"
SERVER_J = "Assets/UI/login_ui/server_list_layout.json"
SECOND_J = "Assets/UI/login_ui/second_password_layout.json"
SELECT_J = "Assets/UI/char_select/char_select_layout.json"
MAKE_TXT = "Assets/UI/char_make/CharMakeNewDlg.decoded.txt"
MAKE_TSV = "Assets/UI/char_make/ui_text_ids.tsv"
LOGIN_CPP = "Source/LingXuJie/LXJLoginWidget.cpp"
SELECT_CPP = "Source/LingXuJie/LXJSelectWidget.cpp"
CREATE_CPP = "Source/LingXuJie/LXJCreationWidget.cpp"

PANEL_FILES = {
    "login_dialog": [LOGIN_CN_J, LOGIN_J, LOGIN_CPP],
    "server_list": [SERVER_J, LOGIN_CPP],
    "second_password": [SECOND_J, LOGIN_CPP],
    "char_select": [SELECT_J, SELECT_CPP],
    "char_make": [MAKE_TXT, MAKE_TSV, CREATE_CPP],
}

STATUSES = (
    "matched",
    "reference_conflict",
    "screenshot_derived",
    "blocked_source",
    "omitted_by_original",
    "deviation_registered",
)
# statuses whose impl_rect must reproduce the source rect
GEOMETRY_STATUSES = ("matched", "reference_conflict", "screenshot_derived", "blocked_source")
TOL = 1e-6


# --------------------------------------------------------------------------- helpers
def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8-sig")


def _sha(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _num(value) -> float:
    return float(value)


def _same(a, b, tol: float = TOL) -> bool:
    return abs(float(a) - float(b)) <= tol


def _num_list(value) -> bool:
    return isinstance(value, list) and all(
        isinstance(x, (int, float)) and not isinstance(x, bool) for x in value
    )


def _make_item(element: str, fixed, text=None, compare=None):
    fixed = [float(x) for x in fixed]
    if compare is None:
        auto = len(fixed) == 4 and (fixed[2] == 0.0 or fixed[3] == 0.0)
        compare = "xy" if auto else "full"
    return {"element": element, "fixed": fixed, "text": text, "compare": compare}


# --------------------------------------------------------------------------- inventory
def inv_login():
    """CN2025 IDDlg.bin baseline; the 2026 install JSON only for controls CN2025 lacks."""
    cn = json.loads(_read(LOGIN_CN_J))
    ref = json.loads(_read(LOGIN_J))
    d = cn["dialog"]
    t = cn["texts"]
    ref_t = ref["texts"]
    items = []
    add = lambda el, fixed, text=None: items.append(_make_item(el, fixed, text))
    add("dialog.size", d["point"][2:4])
    add("dialog.offset", d["offset"])
    add("title", cn["title"]["point"], t[str(cn["title"]["text_id"])])
    for i, label in enumerate(cn["labels"]):
        add(f"label.{i}", label["point"], t[str(label["text_id"])])
    for i, box in enumerate(cn["editboxes"]):
        add(f"editbox.{i}", box["point"])
    for button in cn["buttons"]:
        key = "button.ok" if button["id"] == "MT_OKBTN" else "button.end"
        add(key, button["point"], button["text"])
    for button in ref["top_buttons"]:
        key = "button.site" if button["id"] == "MT_BTN_SITE" else "button.regist"
        add(key, button["point"], ref_t[str(button["text_id"])])
    cb = ref["checkbox"]
    add("checkbox.box", cb["point"])
    add("checkbox.text", cb["text_point"], ref_t[str(cb["text_id"])])
    badge = ref["badge"]
    add("badge.size", badge["size"])
    add("badge.position", [-badge["right_margin"], badge["content_top"]])
    return items


def inv_server():
    d = json.loads(_read(SERVER_J))["dialog"]
    items = []
    add = lambda el, fixed, text=None, compare=None: items.append(
        _make_item(el, fixed, text, compare)
    )
    add("dialog.size", [d["width"], d["height"]])
    add("dialog.offset", d["offset"])
    add("title", d["title"]["point"], d["title"]["text"])
    # LXJ-725: geometry comes from the fixed CN2025 list control (POINT 30 30 200 350,
    # HEADHEIGHT 23, BODYHEIGHT 25, columns 65 + 120) instead of screenshot measurements.
    # LXJ-734: cListCtrl.cpp:18 m_textRelRect = (3, 4); header (:103-116) draws at
    # abs.x + textRel.left / abs.y + textRel.top, rows (:126-133) at abs.x + textRel.left /
    # abs.y + headHeight + textRel.top + bodyHeight * i.  text_rel is read from the layout
    # JSON so the ledger rows bind the fixed text rect, not the list cell band.
    lc = d["list_ctrl"]
    lx, ly = lc["point"][0], lc["point"][1]
    head_h = lc["head_height"]
    body_h = lc["body_height"]
    col0 = lc["columns"][0]
    col1 = lc["columns"][1]
    text_rel = lc["text_rel"]
    tx = lx + text_rel[0]
    ty = ly + text_rel[1]
    add("header", [tx + col0["width"], ty, col1["width"], head_h], col1["text"])
    top = ty + head_h
    step = body_h
    for i, row in enumerate(d["rows"]):
        y = top + i * step
        add(
            f"row.{row['index']}.number",
            [tx, y, col0["width"], body_h],
            row["number"],
        )
        add(
            f"row.{row['index']}.name",
            [tx + col0["width"], y, col1["width"], body_h],
            row["name"],
        )
    for button in d["buttons"]:
        key = "button.connect" if button["id"] == "Button_ServerConnect" else "button.exit"
        add(key, button["rect"], button["text"])
    return items


def inv_second():
    d = json.loads(_read(SECOND_J))["dialog"]
    items = []
    add = lambda el, fixed, text=None: items.append(_make_item(el, fixed, text))
    add("dialog.size", [d["width"], d["height"]])
    add("dialog.offset", d["offset"])
    add("title", d["title"]["point"], d["title"]["text"])
    add("close", d["close"]["rect"])
    add("input_box", d["edit_box"]["rect"])
    k = d["keypad"]
    for r, row in enumerate(k["rows"]):
        for c, digit in enumerate(row):
            add(
                f"key.{digit}",
                [k["col_x"][c], k["row_y"][r], k["digit_size"][0], k["digit_size"][1]],
            )
    add("key.0", k["zero"]["rect"])
    add("key.delete", k["delete"]["rect"], k["delete"]["text"])
    add("key.confirm", k["confirm"]["rect"], k["confirm"]["text"])
    for i, prompt in enumerate(d["prompts"]):
        add(f"prompt.{i}", prompt["rect"], prompt["text"])
    return items


def inv_select():
    j = json.loads(_read(SELECT_J))
    d = j["dialog"]
    t = j["texts"]
    items = []
    add = lambda el, fixed, text=None: items.append(_make_item(el, fixed, text))
    add("dialog.size", d["point"][2:4])
    add("dialog.offset", d["offset"])
    add("title", j["title"]["point"], t[str(j["title"]["text_id"])])
    add("header.label", j["header_label"]["point"], t[str(j["header_label"]["text_id"])])
    for i, image in enumerate(j["header_images"]):
        add(f"header.{'left' if i == 0 else 'right'}", image["point"], None)
    for button in j["buttons"]:
        add(f"button.{button['func']}", button["point"], button.get("text"))
    # the five slot rows are duplicated in the source's own 'slots' array: consistency check only
    slot_points = [b["point"] for b in j["buttons"][2:7]]
    if slot_points != [s["point"] for s in j["slots"]]:
        raise ValueError("char_select_layout.json: slots[] disagrees with buttons[2:7]")
    return items


def _make_text_ids():
    ids = {}
    for line in _read(MAKE_TSV).splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 2:
            ids[parts[0].strip()] = parts[1].strip()
    return ids


def inv_make():
    text_ids = _make_text_ids()
    lines = _read(MAKE_TXT).splitlines()
    items = []
    header_point = None
    header_offset = None
    blocks = []
    for i, line in enumerate(lines):
        if not line.startswith("\t$"):
            m = re.match(r"^\s*#POINT\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)", line)
            if m and header_point is None:
                header_point = [int(x) for x in m.groups()]
            m = re.match(r"^\s*#OFFSET\s+(-?\d+)\s+(-?\d+)", line)
            if m and header_offset is None:
                header_offset = [int(x) for x in m.groups()]
            continue
        m = re.match(r"^\t\$(\w+)(.*)$", line)
        if not m or m.group(1) == "CHARMAKEDLG":
            continue
        blocks.append(i)
    if header_point is None or header_offset is None:
        raise ValueError("CharMakeNewDlg.decoded.txt: header #POINT/#OFFSET not found")
    items.append(_make_item("dialog.size", header_point[2:4]))
    items.append(_make_item("dialog.offset", header_offset))
    for n, start in enumerate(blocks):
        end = blocks[n + 1] if n + 1 < len(blocks) else len(lines)
        body = lines[start:end]
        point = None
        text = None
        for line in body:
            m = re.match(r"^\s*#POINT\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)", line)
            if m and point is None:
                point = [int(x) for x in m.groups()]
            m = re.match(r"^\s*#(?:TEXT|BTNTEXT)\s+(\d+)\s*$", line)
            if m and text is None:
                text = text_ids.get(m.group(1), f"?{m.group(1)}")
        if point is None:
            raise ValueError(f"char_make block at line {start + 1} has no #POINT")
        items.append(_make_item(f"block.{start + 1}", point, text))
    return items


def build_inventory():
    return {
        "login_dialog": inv_login(),
        "server_list": inv_server(),
        "second_password": inv_second(),
        "char_select": inv_select(),
        "char_make": inv_make(),
    }


# --------------------------------------------------------------------------- anchors
def _split_args(text: str):
    args = []
    depth = 0
    current = []
    in_string = False
    for ch in text:
        if ch == '"':
            in_string = not in_string
        if not in_string:
            if ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth -= 1
            elif ch == "," and depth == 0:
                args.append("".join(current).strip())
                current = []
                continue
        current.append(ch)
    tail = "".join(current).strip()
    if tail:
        args.append(tail)
    return args


def _numeric_call_rect(literal: str):
    """Return the last four numeric arguments if the literal is a call ending in ');'."""
    s = literal.strip()
    if not s.endswith(");"):
        return None
    k = s.find("(")
    if k < 0:
        return None
    inner = s[k + 1: s.rfind(")")]
    args = _split_args(inner)
    if len(args) < 4:
        return None
    nums = []
    for arg in args[-4:]:
        m = re.fullmatch(r"(-?\d+(?:\.\d*)?)f?", arg.strip())
        if not m:
            return None
        nums.append(float(m.group(1)))
    return nums


def _rect_matches(rect, fixed, compare):
    if not _num_list(rect):
        return f"impl_rect is not a numeric list: {rect!r}"
    if compare == "xy":
        if len(rect) != 4:
            return "compare=xy needs a 4-number impl_rect"
        if not (_same(rect[0], fixed[0]) and _same(rect[1], fixed[1])):
            return f"impl xy {rect[:2]} != fixed xy {fixed[:2]}"
        if rect[2] <= 0 or rect[3] <= 0:
            return f"impl size must be positive: {rect[2:4]}"
        return None
    if len(rect) != len(fixed):
        return f"impl_rect length {len(rect)} != fixed length {len(fixed)}"
    for a, b in zip(rect, fixed):
        if not _same(a, b):
            return f"impl_rect {rect} != fixed {fixed}"
    return None


def _panel_status(rows):
    statuses = {r.get("status") for r in rows}
    for status in ("deviation_registered", "blocked_source", "reference_conflict",
                   "screenshot_derived", "omitted_by_original"):
        if status in statuses:
            return status
    return "matched"


# --------------------------------------------------------------------------- evaluate
def evaluate(ledger, inventory, texts, sha_map, strict=False):
    errors = []
    counts = {s: 0 for s in STATUSES}
    per_panel = {}

    if not isinstance(ledger, dict) or ledger.get("task") != "LXJ-723":
        return ["ledger is not a dict with task == LXJ-723"], counts, per_panel
    panels = ledger.get("panels")
    if not isinstance(panels, dict):
        return ["ledger.panels is missing"], counts, per_panel
    for name in inventory:
        if name not in panels:
            errors.append(f"ledger is missing panel {name}")
    for name in panels:
        if name not in inventory:
            errors.append(f"ledger has unknown panel {name}")

    sources = ledger.get("sources")
    if not isinstance(sources, dict):
        errors.append("ledger.sources is missing")
        sources = {}
    for name, files in PANEL_FILES.items():
        entries = sources.get(name)
        if not isinstance(entries, list):
            errors.append(f"sources[{name}] is missing")
            continue
        seen = {}
        for entry in entries:
            if not isinstance(entry, dict) or "path" not in entry or "sha256" not in entry:
                errors.append(f"sources[{name}] has a malformed entry: {entry!r}")
                continue
            seen[entry["path"]] = entry["sha256"]
        for rel in files:
            if rel not in seen:
                errors.append(f"sources[{name}] does not pin {rel}")
            elif sha_map.get(rel) != seen[rel]:
                errors.append(f"sources[{name}] sha256 mismatch for {rel}")
        for rel in seen:
            if rel not in files:
                errors.append(f"sources[{name}] pins an unexpected file {rel}")

    for name, inv_items in inventory.items():
        panel = panels.get(name)
        if not isinstance(panel, dict):
            continue
        rows = panel.get("elements")
        if not isinstance(rows, list):
            errors.append(f"panel {name}: elements is not a list")
            continue
        inv_by_key = {item["element"]: item for item in inv_items}
        seen_keys = set()
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("element"), str):
                errors.append(f"panel {name}: malformed row {row!r}")
                continue
            key = row["element"]
            if key in seen_keys:
                errors.append(f"panel {name}: duplicate element {key}")
            seen_keys.add(key)
            status = row.get("status")
            if status not in STATUSES:
                errors.append(f"panel {name}/{key}: invalid status {status!r}")
                continue
            counts[status] += 1
            item = inv_by_key.get(key)
            if item is None:
                errors.append(f"panel {name}/{key}: element not present in the fixed source inventory")
                continue
            where = f"panel {name}/{key}"
            # fixed equals source
            fixed = row.get("fixed")
            if not _num_list(fixed) or len(fixed) != len(item["fixed"]):
                errors.append(f"{where}: fixed {fixed!r} is not a numeric list like the source")
                continue
            if any(not _same(a, b) for a, b in zip(fixed, item["fixed"])):
                errors.append(f"{where}: fixed {fixed} != source {item['fixed']}")
            compare = row.get("compare")
            if compare != item["compare"]:
                # a text row may compare only x/y when the source box is the glyph-tight label box;
                # the ledger must then carry a size_note that states both sizes.
                relaxed = (
                    compare == "xy"
                    and item["compare"] == "full"
                    and item["text"] is not None
                    and isinstance(row.get("size_note"), str)
                    and row["size_note"].strip() != ""
                )
                if not relaxed:
                    errors.append(f"{where}: compare {compare!r} != expected {item['compare']!r}")
            # text equals source
            row_text = row.get("text") or None
            src_text = item["text"] or None
            if row_text != src_text:
                errors.append(f"{where}: text {row_text!r} != source {src_text!r}")
            # status-specific notes
            if status == "deviation_registered":
                if not (isinstance(row.get("note"), str) and row["note"].strip()):
                    errors.append(f"{where}: deviation_registered needs a note")
                if not (isinstance(row.get("registered_in"), str) and row["registered_in"].strip()):
                    errors.append(f"{where}: deviation_registered needs registered_in")
            # implementation rect
            impl = row.get("impl_rect")
            if status in GEOMETRY_STATUSES:
                if impl is None:
                    errors.append(f"{where}: impl_rect is missing for status {status}")
                else:
                    check_compare = "xy" if (compare == "xy" and item["compare"] == "full") else item["compare"]
                    problem = _rect_matches(impl, item["fixed"], check_compare)
                    if problem:
                        errors.append(f"{where}: {problem}")
            elif impl is not None:
                problem = _rect_matches(impl, item["fixed"], "full") if len(impl) == len(item["fixed"]) else "impl_rect length differs from fixed"
                if problem and status == "omitted_by_original":
                    errors.append(f"{where}: omitted_by_original carries an impl_rect that does not match: {problem}")
                # deviation_registered may legitimately carry a different rect
            # anchors
            anchor = row.get("anchor")
            if not isinstance(anchor, dict):
                errors.append(f"{where}: anchor is missing")
            else:
                rel = anchor.get("file")
                literals = anchor.get("literals")
                if rel not in texts:
                    errors.append(f"{where}: anchor file {rel!r} is not a tracked source")
                elif not isinstance(literals, list) or not literals:
                    errors.append(f"{where}: anchor.literals is empty")
                else:
                    file_norm = _norm(texts[rel])
                    for literal in literals:
                        if not isinstance(literal, str) or not literal.strip():
                            errors.append(f"{where}: empty anchor literal")
                            continue
                        if _norm(literal) not in file_norm:
                            errors.append(f"{where}: literal not found in {rel}: {literal!r}")
                            continue
                        nums = _numeric_call_rect(literal)
                        if nums is not None and _num_list(impl) and len(impl) == 4:
                            if any(not _same(a, b) for a, b in zip(nums, impl)):
                                errors.append(
                                    f"{where}: literal call rect {nums} != impl_rect {impl} ({literal!r})"
                                )
            # implementation text literal
            if src_text is not None:
                impl_text = row.get("impl_text")
                if not isinstance(impl_text, str) or not impl_text.strip():
                    errors.append(f"{where}: impl_text is missing for source text {src_text!r}")
                else:
                    rel = (anchor or {}).get("file") if isinstance(anchor, dict) else None
                    if rel in texts and _norm(impl_text) not in _norm(texts[rel]):
                        errors.append(f"{where}: impl_text {impl_text!r} not found in {rel}")
        for key in inv_by_key:
            if key not in seen_keys:
                errors.append(f"panel {name}: source element {key} has no ledger row")
        per_panel[name] = _panel_status(rows)
        declared = panel.get("status")
        if declared is not None and declared != per_panel[name]:
            errors.append(f"panel {name}: declared status {declared!r} != computed {per_panel[name]!r}")

    if strict:
        for name, panel in panels.items():
            if not isinstance(panel, dict) or not isinstance(panel.get("elements"), list):
                continue
            for row in panel["elements"]:
                if isinstance(row, dict) and row.get("status") != "matched":
                    errors.append(
                        f"strict: panel {name}/{row.get('element')} is {row.get('status')} (not matched)"
                    )
    return errors, counts, per_panel


def _load_all():
    ledger = json.loads(_read(LEDGER_REL))
    inventory = build_inventory()
    rels = sorted({rel for files in PANEL_FILES.values() for rel in files})
    texts = {rel: _read(rel) for rel in rels}
    sha_map = {rel: _sha(rel) for rel in rels}
    return ledger, inventory, texts, sha_map


def _counts_line(counts, per_panel, strict):
    parts = " ".join(f"{s}={counts.get(s, 0)}" for s in STATUSES)
    return (
        f"ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels={len(per_panel)} "
        f"elements={sum(counts.values())} {parts} strict={'clean' if strict else 'not-requested'}"
    )


# --------------------------------------------------------------------------- self-test
def _self_test():
    ledger, inventory, texts, sha_map = _load_all()
    baseline, _, _ = evaluate(ledger, inventory, texts, sha_map)
    if baseline:
        print("SELF-TEST: FAIL (baseline ledger already has errors)")
        for err in baseline[:10]:
            print("  -", err)
        return 1
    cases = []

    def add_case(name, mutate):
        broken = copy.deepcopy(ledger)
        mutate(broken)
        errs, _, _ = evaluate(broken, inventory, texts, sha_map)
        cases.append((name, errs))

    def first_row(broken, panel):
        return broken["panels"][panel]["elements"][0]

    add_case("dropped-row", lambda b: b["panels"]["login_dialog"]["elements"].pop(0))
    add_case("extra-row", lambda b: b["panels"]["login_dialog"]["elements"].append(
        dict(first_row(b, "login_dialog"), element="bogus.extra")))
    add_case("duplicate-row", lambda b: b["panels"]["login_dialog"]["elements"].append(
        copy.deepcopy(first_row(b, "login_dialog"))))
    add_case("fixed-tamper", lambda b: first_row(b, "login_dialog")["fixed"].__setitem__(0, 999))
    add_case("impl-rect-tamper", lambda b: b["panels"]["login_dialog"]["elements"][3].__setitem__(
        "impl_rect", [20.0, 32.0, 30.0, 19.0]))
    add_case("xy-zero-size", lambda b: b["panels"]["login_dialog"]["elements"][2].__setitem__(
        "impl_rect", [15.0, 3.0, 0.0, 16.0]))
    add_case("missing-literal", lambda b: b["panels"]["login_dialog"]["elements"][2]["anchor"].__setitem__(
        "literals", ["this literal is not in the file"]))
    add_case("numeric-anchor-mismatch", lambda b: b["panels"]["login_dialog"]["elements"][2]["anchor"].__setitem__(
        "literals", ["LoginWidgetPlace(Canvas, Cancel, 107.f, 114.f, 56.f, 19.f);"]))
    add_case("bad-status", lambda b: b["panels"]["login_dialog"]["elements"][2].__setitem__("status", "verified"))
    add_case("deviation-without-note", lambda b: b["panels"]["login_dialog"]["elements"][2].update(
        {"status": "deviation_registered", "registered_in": "x", "note": ""}))
    add_case("missing-impl-text", lambda b: b["panels"]["login_dialog"]["elements"][2].pop("impl_text"))
    add_case("wrong-text", lambda b: b["panels"]["login_dialog"]["elements"][2].__setitem__("text", "not the text"))
    add_case("bad-source-sha", lambda b: b["sources"]["login_dialog"][0].__setitem__("sha256", "0" * 64))
    add_case("compare-flag-tamper", lambda b: b["panels"]["login_dialog"]["elements"][2].__setitem__("compare", "full"))
    # LXJ-725: server_list is fully 'matched' since the fixed CN2025 script replaced the
    # screenshot measurements, so the negative case uses char_make (computed status is
    # 'deviation_registered' because of its three registered CharMake deviations).
    add_case("panel-status-tamper", lambda b: b["panels"]["char_make"].__setitem__("status", "matched"))

    failed = 0
    for name, errs in cases:
        if not errs:
            failed += 1
            print(f"SELF-TEST: FAIL ({name} was not detected)")
    if failed:
        return 1
    # strict must reject the real ledger because non-matched rows exist
    strict_errs, _, _ = evaluate(ledger, inventory, texts, sha_map, strict=True)
    if not strict_errs:
        print("SELF-TEST: FAIL (strict did not reject non-matched rows)")
        return 1
    print(f"SELF-TEST: PASS (baseline clean; {len(cases)} negative cases detected; strict rejects non-matched)")
    return 0


# --------------------------------------------------------------------------- main
def main(argv=None):
    parser = argparse.ArgumentParser(description="LXJ-723 original-client UI alignment gate")
    parser.add_argument("--check", action="store_true", help="verify the ledger against sources and C++")
    parser.add_argument("--strict", action="store_true", help="with --check: require every row to be matched")
    parser.add_argument("--self-test", action="store_true", help="negative tests of the gate itself")
    parser.add_argument("--inventory", metavar="PATH", help="write the source-derived inventory as JSON")
    args = parser.parse_args(argv)

    if args.inventory:
        target = Path(args.inventory)
        if not target.is_absolute():
            target = ROOT / target
        target.parent.mkdir(parents=True, exist_ok=True)
        inventory = build_inventory()
        target.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"INVENTORY: {sum(len(v) for v in inventory.values())} elements -> {target}")
        if not (args.check or args.self_test):
            return 0

    if not args.check and not args.self_test:
        parser.print_help()
        return 2

    rc = 0
    if args.check:
        ledger, inventory, texts, sha_map = _load_all()
        errors, counts, per_panel = evaluate(ledger, inventory, texts, sha_map, strict=args.strict)
        if errors:
            print(f"ORIGINAL_REPLICA_P4_UI_ALIGNMENT: FAIL errors={len(errors)}")
            for err in errors:
                print("  -", err)
            rc = 1
        else:
            print(_counts_line(counts, per_panel, args.strict))
            per_panel_line = " ".join(f"{name}={status}" for name, status in per_panel.items())
            print(f"PANELS: {per_panel_line}")
    if args.self_test:
        rc = _self_test() or rc
    return rc


if __name__ == "__main__":
    sys.exit(main())
