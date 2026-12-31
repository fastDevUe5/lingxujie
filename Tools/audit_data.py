"""Data-level audit of the Lanzhou 17 reconstruction (fixed-payload pipeline, LXJ-465/466; lights LXJ-469).

The old OBJ / V-flip / ground-bake / props checks are RETIRED: they read research intermediates
(`stm_exact/`, `maps/`, `terrain/`) that no longer exist after the 2026-12-15 research rebuild
(NEXT-SESSION 486).  The data truth is now `Saved/ReplicaMap/17/` written by
`Tools/replica_map_convert.py`; the UE import is audited by `Tools/replica_map_verify.py`.

This gate checks the frozen fixed-payload data side (ledger hash, 11 input hashes, 115 output
hashes, counts) and that `Docs/SKILL-MAP-RECON.md` still restates the pipeline contract.

    py Tools/audit_data.py
Expected last line: skill doc : matches FIXED_PAYLOAD_17
"""
import os
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(PROJECT, "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import replica_map_verify as V  # noqa: E402

SKILL_DOC = os.path.join(PROJECT, "Docs", "SKILL-MAP-RECON.md")
SKILL_TOKENS = (
    "replica_map_convert.py --verify-inputs",
    "replica_map_convert.py --convert",
    "replica_map_convert.py --verify",
    "replica_map_import.py --verify-inputs",
    "replica_map_verify.py",
    "replica_map_materials.py",
    "replica_map_lighting.py",
    "replica_map_objects.py",
    "replica_map19_objects.py",
    "replica_map_fx.py",
    "replica_map_scatter.py",
    "MI_pfefab_tree_leaves_9",
    "FIXED_PAYLOAD_17",
    "(clientX, clientHeight, -clientZ) × 0.01",
)
EXPECTED_INPUTS = 11
EXPECTED_OUTPUTS = 115


def check_skill_doc():
    if not os.path.exists(SKILL_DOC):
        print("skill doc       : MISSING Docs/SKILL-MAP-RECON.md")
        return False
    with open(SKILL_DOC, encoding="utf-8") as handle:
        text = handle.read()
    missing = [token for token in SKILL_TOKENS if token not in text]
    if missing:
        print("skill doc       : OUT OF DATE, missing %s" % missing)
        return False
    print("skill doc       : matches FIXED_PAYLOAD_17")
    return True


def main():
    print("== Lanzhou reconstruction - data audit (fixed payload 17) ==")
    ledger, info = V.check_data_side()
    input_ok = EXPECTED_INPUTS - info["input_mismatch"]
    output_ok = EXPECTED_OUTPUTS - info["output_mismatch"]
    print("inputs          : %d/%d match" % (input_ok, EXPECTED_INPUTS))
    print("outputs         : %d/%d hashes match" % (output_ok, EXPECTED_OUTPUTS))
    if info.get("ledger_sha"):
        print("ledger          : sha256 %s" % info["ledger_sha"])
    for problem in info["problems"]:
        print("PROBLEM         : %s" % problem)
    print("old OBJ/V-flip/ground/props checks: RETIRED "
          "(research stm_exact/, maps/, terrain/ removed in research rebuild 486)")
    skill_ok = check_skill_doc()
    data_ok = (ledger is not None and not info["problems"]
               and info["input_mismatch"] == 0 and info["output_mismatch"] == 0)
    return 0 if data_ok and skill_ok else 1


if __name__ in ("__main__", "__mcp__"):
    raise SystemExit(main())
