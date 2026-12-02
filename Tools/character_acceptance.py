#!/usr/bin/env python3
"""One-command, read-only acceptance for the current character replica.

Run through Tools/check_character_replica.sh. This does not rebuild or modify a
character asset. It acquires fresh official UE CPU-skinning data, compares both
the glTF implementation and the original MOD/ANM target, checks materials,
captures the fixed camera, restores the real viewport, and writes PASS/FAIL
reports under Saved/CharacterAcceptance.
"""

import json
import os
import shutil
import subprocess
import sys
import traceback
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Saved", "CharacterAcceptance")
SKINNING_OUT = os.path.join(OUT, "Skinning")
UE_JSON = os.path.join(ROOT, "Saved", "UpperBodySkinning", "ue_lod0_t0.json")
GLTF = os.path.join(ROOT, "Assets", "Moxiang", "ue_import", "character", "character_replica.gltf")
ORIGINAL_JSON = os.path.join(OUT, "original_comparison.json")
SCREENSHOT = os.path.join(OUT, "character.png")
REPORT_JSON = os.path.join(OUT, "report.json")
REPORT_MD = os.path.join(OUT, "report.md")
RUN_LOG = os.path.join(OUT, "run.log")
BASH = shutil.which("bash") or r"C:\Program Files\Git\bin\bash.exe"
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass


class StepFailure(RuntimeError):
    pass


class Acceptance:
    def __init__(self):
        self.steps = []
        self.checks = []
        self.log_lines = []

    def run(self, name, args, required=True, contains=None):
        printable = " ".join('"%s"' % a if " " in a else a for a in args)
        print("RUN", name)
        self.log_lines.extend(["", "===== %s =====" % name, "$ " + printable])
        result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
        output = (result.stdout or "") + (result.stderr or "")
        self.log_lines.append(output.rstrip())
        record = {"name": name, "command": args, "returncode": result.returncode}
        self.steps.append(record)
        ok = result.returncode == 0 and (contains is None or contains in output)
        record["passed"] = ok
        if not ok:
            self.log_lines.append("STEP FAILED: %s" % name)
            if required:
                raise StepFailure("%s failed (exit %d)%s" %
                                  (name, result.returncode,
                                   "" if contains is None else " or missing " + contains))
        return output

    def bash(self, name, *args, **kwargs):
        return self.run(name, [BASH] + list(args), **kwargs)

    def py(self, name, *args, **kwargs):
        return self.run(name, [sys.executable] + list(args), **kwargs)

    def check(self, name, passed, evidence):
        self.checks.append({"name": name, "passed": bool(passed), "evidence": evidence})
        print("CHECK", "PASS" if passed else "FAIL", name, evidence)

    def flush_log(self):
        os.makedirs(OUT, exist_ok=True)
        with open(RUN_LOG, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("\n".join(self.log_lines) + "\n")


def restore_view(app):
    try:
        app.bash("restore character viewport", "Tools/uepy.sh",
                 "Tools/character_acceptance_restore_ue.py", contains="RESULT: character sections and viewport restored")
        return True
    except Exception as error:  # report the original failure after this best effort
        app.log_lines.append("RESTORE FAILED: %r" % error)
        return False


def write_report(app, status, failure=None):
    app.flush_log()
    report = {
        "schema_version": 1,
        "status": status,
        "generated_at": datetime.now().astimezone().isoformat(),
        "mesh": "SK_Character_Replica112",
        "animation": "stand_default frame 0",
        "failure": failure,
        "checks": app.checks,
        "steps": [{k: v for k, v in step.items() if k != "command"} for step in app.steps],
        "artifacts": {"report": REPORT_MD, "json": REPORT_JSON, "log": RUN_LOG,
                      "screenshot": SCREENSHOT, "original_comparison": ORIGINAL_JSON,
                      "skinning_comparison": os.path.join(SKINNING_OUT, "comparison.json")},
        "scope": "Current Replica112 hair/face selection, frame 0, fixed camera, official CPU skinning and material state.",
        "blind_spots": [
            "Not original-client pixels; the supplied low-resolution reference is only a direction reference.",
            "No other animation frames, hairstyles, faces, cameras or full-project tests.",
            "No full-triangle penetration test in this acceptance command.",
            "Documented body/face authoring adjustments are reported, not treated as zero source error.",
        ],
    }
    with open(REPORT_JSON, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)

    lines = ["# 角色复刻一键验收报告", "", "**总结果：%s**" % status, "",
             "- 资产：`SK_Character_Replica112`", "- 动画：`stand_default` 第 0 帧",
             "- 时间：`%s`" % report["generated_at"], ""]
    if failure:
        lines.extend(["## 中断原因", "", "`%s`" % failure.replace("`", "'"), ""])
    lines.extend(["## 验收项", "", "| 项目 | 结果 | 证据 |", "| --- | --- | --- |"])
    for item in app.checks:
        evidence = str(item["evidence"]).replace("|", "\\|").replace("\n", " ")
        lines.append("| %s | %s | %s |" %
                     (item["name"], "PASS" if item["passed"] else "FAIL", evidence))
    lines.extend(["", "## 产物", "",
                  "- 固定机位图：`Saved/CharacterAcceptance/character.png`",
                  "- 原作对账：`Saved/CharacterAcceptance/original_comparison.json`",
                  "- UE／glTF 对账：`Saved/CharacterAcceptance/Skinning/comparison.json`",
                  "- 完整日志：`Saved/CharacterAcceptance/run.log`",
                  "- 机器可读结果：`Saved/CharacterAcceptance/report.json`", "",
                  "## 覆盖与盲区", "", report["scope"], ""])
    lines.extend("- " + item for item in report["blind_spots"])
    with open(REPORT_MD, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    app = Acceptance()
    status, failure = "FAIL", None
    restored = False
    try:
        app.py("preflight before acceptance", os.path.join(ROOT, "Tools", "preflight.py"),
               contains="PREFLIGHT: ready")
        app.check("前置日志与工作流", True, "PREFLIGHT: ready")

        schema = app.py("CN2025 source schema gate", os.path.join(ROOT, "Tools", "character_source_schema.py"),
                        "--check", contains="CHARACTER_SOURCE_SCHEMA: PASS")
        app.check("原作数据口径", "CHARACTER_SOURCE_SCHEMA: PASS" in schema,
                  "ModList M/W=954；11,819 条非零外观记录均按 col32 解析；禁止 col3 回退")

        parts = app.py("creation option gate", os.path.join(ROOT, "Tools", "character_options.py"),
                       "--check", contains="CHECK: 32/32 parts resolved; PASS")
        app.check("创建选项门禁", "CHECK: 32/32 parts resolved; PASS" in parts,
                  "男/女各 8 发型、8 脸型；hair 6～8 = m_hair_11/12/13")

        acquisition = app.bash("fresh official UE CPU skinning", "Tools/uepy.sh",
                               "Tools/character_acceptance_ue.py",
                               contains="RESULT: fresh official CPU skinning acquired")
        with open(UE_JSON, encoding="utf-8") as handle:
            ue = json.load(handle)
        app.check("UE 蒙皮数据是本轮新采样", ue["mesh_name"] == "SK_Character_Replica112" and
                  ue["bone_count"] == 112 and ue["render_vertex_count"] == 908,
                  "%s；%d bones；%d render vertices" %
                  (ue["mesh_name"], ue["bone_count"], ue["render_vertex_count"]))

        materials = app.bash("material and skeleton checks", "Tools/uepy.sh",
                             "Tools/character_check.py", contains="TOTAL: OK")
        app.check("材质与骨架", "TOTAL: OK" in materials and "RESULT: OK" in materials,
                  "9 个材质槽；112 bones；TOTAL: OK")

        app.py("UE versus glTF", os.path.join(ROOT, "Tools", "compare_upper_body_skinning.py"),
               "--ue", UE_JSON, "--gltf", GLTF, "--out-dir", SKINNING_OUT,
               contains="RESULT: COMPARED")
        with open(os.path.join(SKINNING_OUT, "comparison.json"), encoding="utf-8") as handle:
            skinning = json.load(handle)
        full = skinning["full_mesh"]
        conversion = skinning["conversion"]
        app.check("UE／glTF 全网格动画", skinning["status"] == "COMPARED" and
                  full["pairs"] == 908 and full["pair_max_mm"] <= 0.1 and skinning["nan_inf"] == 0,
                  "908 点；mean/max=%.6f/%.6f mm；NaN/Inf=0" %
                  (full["pair_mean_mm"], full["pair_max_mm"]))
        app.check("绑定坐标残差", conversion["bind_residual_mm_max"] <= 0.01,
                  "mean/max=%.6f/%.6f mm" %
                  (conversion["bind_residual_mm_mean"], conversion["bind_residual_mm_max"]))

        app.py("original MOD and ANM comparison", os.path.join(ROOT, "Tools", "compare_character_to_original.py"),
               "--gltf", GLTF, "--ue", UE_JSON, "--out", ORIGINAL_JSON,
               contains="RESULT: COMPARED")
        with open(ORIGINAL_JSON, encoding="utf-8") as handle:
            original = json.load(handle)
        hair_name = original["hair"] + "_mat0"
        face_name = original["face"] + "_mat0"
        hair = original["parts"][hair_name]
        hair_gltf = hair["gltf_vs_original_mm"]
        hair_ue = hair["ue_vs_original_mm"]
        app.check("头发方向与原作目标", original["coordinated_mirror"] and
                  hair_gltf["max_mm"] <= 0.1 and hair_ue["max_mm"] <= 0.1 and
                  hair_ue["over_0_1mm"] == 0,
                  "发头共同镜像目标；220 点；glTF max=%.9g mm；UE max=%.9g mm；over 0.1 mm=0" %
                  (hair_gltf["max_mm"], hair_ue["max_mm"]))
        face = original["parts"][face_name]["ue_vs_original_mm"]
        expected_eye_points = 20 if original["face"] == "m_face01" else 0
        app.check("脸部仅含已记录眼部加工", face["over_0_1mm"] == expected_eye_points,
                  "face01 预期 20 个眼部加工点；实际 over 0.1 mm=%d；max=%.6f mm" %
                  (face["over_0_1mm"], face["max_mm"]))

        capture_args = os.path.join(OUT, "capture_args.json")
        with open(capture_args, "w", encoding="utf-8") as handle:
            json.dump({"captureTransform": {"location": {"x": -7.0, "y": -38.0, "z": 165.0},
                                            "rotation": {"pitch": -3.0, "yaw": 90.0, "roll": 0.0}},
                       "annotations": {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0,
                                       "maxLabelDistance": 0, "classFilter": None, "maxLabels": 0},
                       "bShowUI": False}, handle, indent=2)
        raw_capture = os.path.join(OUT, "capture_raw.json")
        for stale in (raw_capture, os.path.splitext(raw_capture)[0] + ".png", SCREENSHOT):
            try:
                os.remove(stale)
            except FileNotFoundError:
                pass
        app.py("fixed-camera viewport capture", os.path.join(ROOT, "Tools", "mcp.py"),
               "--toolset", "EditorToolset.EditorAppToolset", "--tool", "CaptureViewport",
               "--args-file", capture_args, "--out-file", raw_capture, contains="wrote")
        if not os.path.isfile(raw_capture):
            raise StepFailure("viewport capture returned no JSON payload")
        app.py("decode viewport PNG", os.path.join(ROOT, "Tools", "mcp_capture.py"),
               raw_capture, SCREENSHOT, contains="image")
        with open(SCREENSHOT, "rb") as handle:
            png_signature = handle.read(8)
        app.check("固定机位截图", png_signature == b"\x89PNG\r\n\x1a\n" and os.path.getsize(SCREENSHOT) > 10000,
                  "(-7,-38,165)；yaw 90；pitch -3；FOV 90；%d bytes" % os.path.getsize(SCREENSHOT))

        restored = restore_view(app)
        app.check("完整材质与真实视口恢复", restored,
                  "全部 section 显示；(-29,-265,116)；yaw 90；pitch -6" if restored else "恢复失败，见 run.log")

        app.py("session log gate", os.path.join(ROOT, "Tools", "log_scan.py"), "--session",
               contains="RESULT: 0 problem")
        app.py("preflight after acceptance", os.path.join(ROOT, "Tools", "preflight.py"),
               contains="PREFLIGHT: ready")
        app.check("验收后日志与工作流", True, "RESULT: 0；PREFLIGHT: ready")
        status = "PASS" if all(item["passed"] for item in app.checks) else "FAIL"
    except Exception as error:
        failure = "%s: %s" % (type(error).__name__, error)
        app.log_lines.extend(["", "UNHANDLED ACCEPTANCE FAILURE", traceback.format_exc()])
        if not restored:
            restored = restore_view(app)
        app.check("流程完整执行", False, failure)
    finally:
        write_report(app, status, failure)
    print("CHARACTER_ACCEPTANCE:", status)
    print("REPORT:", REPORT_MD)
    print("SCREENSHOT:", SCREENSHOT)
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
