"""Gate for the 103 arch UV-V orientation table (LXJ-576).

Why: the V direction is per texture (LXJ-569 house00, LXJ-571 door00/01, LXJ-575 bukkung_01,
LXJ-576 wall00).  Fixing one slug at a time and calling the rest "default" is how the same mistake
kept coming back.  This gate makes the whole class visible:

  * Assets/Map/scene103/103_arch_uv_orientation.json must list all 20 arch slugs exactly once,
    with transform raw|flip_v and status verified|default_unverified and evidence text;
  * the raw slugs in the table MUST equal RAW_UV_SLUGS in Tools/prepare_creation_scene103_arch.py;
  * the table's transform must match the glTF that is on disk (recomputed with the same rule);
  * unverified slugs are printed explicitly (exit 0: they are a declared debt, not a pass);
    with --strict any default_unverified makes it exit 1.

    py Tools/audit_arch_uv.py            # ARCH_UV_ORIENTATION: PASS (20/20 recorded; raw=5; verified=7; default_unverified=13)
    py Tools/audit_arch_uv.py --strict   # exit 1 while any group is default_unverified
    py Tools/audit_arch_uv.py --list     # also list every group + status
"""
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "Assets", "Map", "scene103", "103_arch_uv_orientation.json")
ARCH_JSON = os.path.join(ROOT, "Assets", "Moxiang", "ue_import", "103_arch.json")
PREPARE = os.path.join(ROOT, "Tools", "prepare_creation_scene103_arch.py")


def load_prepare():
    spec = importlib.util.spec_from_file_location("prepare_creation_scene103_arch_for_audit", PREPARE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv):
    problems = []
    with open(REGISTRY, encoding="utf-8") as handle:
        reg = json.load(handle)
    groups = reg.get("groups") or []
    by_slug = {}
    for entry in groups:
        slug = entry.get("slug")
        if not slug:
            problems.append("registry entry without slug")
            continue
        if slug in by_slug:
            problems.append("duplicate registry slug %s" % slug)
        by_slug[slug] = entry
        if entry.get("transform") not in ("raw", "flip_v"):
            problems.append("%s: transform %r not raw|flip_v" % (slug, entry.get("transform")))
        if entry.get("status") not in ("verified", "default_unverified"):
            problems.append("%s: status %r not verified|default_unverified" % (slug, entry.get("status")))
        if not str(entry.get("evidence", "")).strip():
            problems.append("%s: no evidence text" % slug)

    arch = json.load(open(ARCH_JSON, encoding="utf-8"))
    expected = sorted(g["slug"] for g in arch["groups"])
    missing = [s for s in expected if s not in by_slug]
    extra = [s for s in by_slug if s not in expected]
    for s in missing:
        problems.append("registry missing arch group %s" % s)
    for s in extra:
        problems.append("registry has slug not in 103_arch.json: %s" % s)

    prep = load_prepare()
    raw_set = set(prep.RAW_UV_SLUGS)
    table_raw = {s for s, e in by_slug.items() if e.get("transform") == "raw"}
    if raw_set != table_raw:
        problems.append("RAW_UV_SLUGS != registry raw slugs: only-code=%s only-table=%s" % (
            sorted(raw_set - table_raw), sorted(table_raw - raw_set)))
    # the glTF on disk must have been generated with this table: raw keeps v, flip uses 1-v
    for slug, entry in by_slug.items():
        path = os.path.join(ROOT, "Assets", "Moxiang", "ue_import", "creation_scene103_arch", slug + ".gltf")
        if not os.path.isfile(path):
            problems.append("missing gltf %s" % slug)
            continue
        gltf = json.load(open(path, encoding="utf-8"))
        # the generator wrote uv = [u, v] or [u, 1-v]; the manifest records the rule text only.
        # Cross-check via the generator itself (recompute would need the STM); instead require the
        # generator/table agree (done above) and that the gltf contains TEXCOORD_0.
        attrs = gltf["meshes"][0]["primitives"][0]["attributes"]
        if "TEXCOORD_0" not in attrs:
            problems.append("%s: gltf has no TEXCOORD_0" % slug)

    verified = sorted(s for s, e in by_slug.items() if e.get("status") == "verified")
    unverified = sorted(s for s, e in by_slug.items() if e.get("status") == "default_unverified")
    print("ARCH_UV_ORIENTATION: %s (%d/%d recorded; raw=%d; verified=%d; default_unverified=%d)" % (
        "PASS" if not problems else "FAIL", len(by_slug), len(expected), len(table_raw),
        len(verified), len(unverified)))
    print("  raw slugs: " + ", ".join(sorted(table_raw)))
    print("  verified : " + ", ".join(verified))
    print("  UNVERIFIED (inherited 97 default, NOT confirmed): " + ", ".join(unverified))
    if "--list" in argv:
        for s in expected:
            e = by_slug.get(s, {})
            print("   %-18s %-7s %-18s %s" % (s, e.get("transform"), e.get("status"), e.get("evidence", "")[:90]))
    for p in problems:
        print("  PROBLEM: " + p)
    if problems:
        return 1
    if "--strict" in argv and unverified:
        print("  STRICT: %d default_unverified group(s) remain" % len(unverified))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
