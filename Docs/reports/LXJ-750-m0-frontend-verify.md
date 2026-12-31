# LXJ-750 报告：M0 前端验收补齐（编辑器复跑 scene check + 预览检查 + 两个 M0 单元升级）

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-750.md`；原资产修改：`否`（只跑只读检查脚本与官方测试；未改 Source/Content/Config/原版资产）。

## 1. 做了什么

1. **按规则启动编辑器**（owner 已同意「按你建议继续」）：`Tools/EditorGuard.ps1 -Action restart` → 12:20:52 启动，12:21:08 `MCP server is listening on 127.0.0.1:8000`；`Tools/SetupLayout.ps1` → `editor 0,0 1494x864`、`content 0,870 1494x516`、`layout applied`（fab/chat 未找到跳过）。**编辑器保持运行（pid 6088），未关闭**。
2. 编辑器内依次运行只读 check（各脚本自己加载对应关卡），原始输出见 §2。
3. 更新覆盖矩阵：三个 scene 单元 evidence 刷新为今日复跑；`M0.CHARMAKE.PREVIEW`、`M0.FLOW.ENTER_WORLD` 补 verify+expect 并升 `readback_verified`。
4. 还原编辑器会话态：`Saved/AgentScratch/lxj745_restore.py` 加载 `/Game/Maps/L_Character` → `RebuildInEditor.ps1 -Script Tools/reset_view.py` → `[LingXuJie] VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2`；`Tools/Status.ps1`：`editor running (pid 6088)`、`level: /Game/Maps/L_Character`、`camera 8950, -6200, 3900 yaw 0 pitch -2.0 default view: yes`、`windows: none`。

## 2. 检查结果（2026-12-31 编辑器内实测）

| 检查 | 结果 |
| --- | --- |
| `bash Tools/uepy.sh Tools/login_scene_check.py` | `LOGIN_SCENE: PASS failures=0 \| level=L_Login mode=LXJLoginGameMode arch=20/20 props=36/36 lights=0 camera=LoginSceneCamera(PLAYER0) actors=58`；`INFO anim=11/11 static=25/25 prop_ok=36 mesh_ok=1/1 skel_mesh_ok=7/7` |
| `bash Tools/uepy.sh Tools/select_scene_check.py` | `SELECT_SCENE: PASS failures=0 \| level=L_CharSelect mode=LXJSelectGameMode arch=20/20 props=36/36 lights=4 camera=SelectSceneCamera(PLAYER0) actors=62` |
| `bash Tools/uepy.sh Tools/charmake_scene_check.py` | `CHARMAKE_SCENE: PASS failures=0`（`level=/Game/Maps/L_CharMake actors=65 arch=20/20 props=36/36 prop_ok=36 anim=11/11 static=25/25 mesh_ok=1/1 skel_mesh_ok=7/7 base_slots=7 preview=True mode=LXJCharMakeGameMode`） |
| `bash Tools/uepy.sh Tools/creation_weapons_check.py`（编辑态） | `CREATION_WEAPONS: PASS meshes=14 materials=7 problems=0`（BOUNDS 12 行 ue == gltf_bone_local） |
| `bash Tools/uepy.sh Tools/creation_textures_check.py` | `CREATION_TEXTURES: PASS faces=15 hair=16 skipped=1 problems=0`（`SKIP (source file not extracted) w_face07:w_face_new_01.tif` — 与脚本注释 `faces=16` 差 1，如实记录，非本卡引入） |
| `py Tools/creation_motions_check.py`（纯 python） | `CREATION_MOTIONS: PASS sources=20 slots=20 cloth_bones=22/21 male_cloth_max=59.4 female_cloth_max=48.4 gltf_clips=20 gltf_cloth_max=59.4` |
| `bash Tools/run_tests.sh`（LXJ-749 同日实跑，当时编辑器未运行） | `completed=185 failed=0` / `ALL TESTS PASSED`；`LingXuJie.OfflineFrontend.FirstRunPath` / `ReturnWithCharacterPath` / `GuardsAndRejections` / `NamesAndGuards` / `TransitionTable` 均 Success |

说明：本轮没有在编辑器运行时重跑 `run_tests.sh`（其脚本提示编辑器开着可能抢占锁）；沿用同日 LXJ-749 的实跑结果，源码自那以后未改。

## 3. 覆盖矩阵更新

| 单元 | 变更 | verify / expect / evidence |
| --- | --- | --- |
| `M0.LOGIN.SCENE` | evidence 刷新（状态不变 readback_verified） | 加：LXJ-750（2026-12-31）编辑器复跑 PASS（failures=0 actors=58） |
| `M0.SELECT.SCENE` | evidence 刷新 | 加：LXJ-750（2026-12-31）复跑 PASS（failures=0 actors=62） |
| `M0.CHARMAKE.SCENE` | evidence 刷新 | 加：LXJ-750（2026-12-31）复跑 PASS（failures=0 actors=65 preview=True） |
| `M0.CHARMAKE.PREVIEW` | `implemented → readback_verified` | verify `py Tools/creation_motions_check.py` → `CREATION_MOTIONS: PASS ...`；evidence 含 CREATION_WEAPONS PASS / CREATION_TEXTURES PASS（skipped=1）/ CHARMAKE_SCENE preview=True |
| `M0.FLOW.ENTER_WORLD` | `implemented → readback_verified` | verify `bash Tools/run_tests.sh` → `ALL TESTS PASSED`；evidence：LXJ-749 run_tests 185/0 的 OfflineFrontend 测试（WorldEnterRequested→World、LogoutRequested→ServerList）+ LXJ-586/587 Shipping 真启动进 17 图 |

`Docs/REPLICA-COVERAGE.md` 重生成：`STATUS: not_started=5 extracted=3 implemented=9 readback_verified=14 original_verified=0 blocked=2`（33 单元不变）。
**M0 8/8 单元 `readback_verified`** —— M0 退出条件满足（该层全部 readback_verified 及以上 / 已登记缺口）。`Docs/plans/replica-global-plan.md` §3「M0 当前」与 §7 第 3 条同步已更新。

## 4. 怎么验证的

```bash
bash Tools/uepy.sh Tools/login_scene_check.py      # -> LOGIN_SCENE: PASS failures=0 | ...
bash Tools/uepy.sh Tools/select_scene_check.py     # -> SELECT_SCENE: PASS failures=0 | ...
bash Tools/uepy.sh Tools/charmake_scene_check.py   # -> CHARMAKE_SCENE: PASS failures=0
bash Tools/uepy.sh Tools/creation_weapons_check.py # -> CREATION_WEAPONS: PASS meshes=14 materials=7 problems=0
bash Tools/uepy.sh Tools/creation_textures_check.py# -> CREATION_TEXTURES: PASS faces=15 hair=16 skipped=1 problems=0
py Tools/creation_motions_check.py                 # -> CREATION_MOTIONS: PASS sources=20 ... gltf_cloth_max=59.4
py Tools/replica_coverage.py --write && py Tools/replica_coverage.py --check
# -> REPLICA_COVERAGE: PASS units=33 m0=8 m1=10 m2=2 m3=7 x=6 unverified_claims=0
#    STATUS: not_started=5 extracted=3 implemented=9 readback_verified=14 original_verified=0 blocked=2
py Tools/audit_original_client_plan.py   # ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/preflight.py                    # PREFLIGHT: ready
bash Tools/audit_tooling.sh              # RESULT: clean
bash Tools/log_scan.sh                   # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                   # skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 仍在，非本卡引入）
py Tools/harvest_skill.py --check        # class register is up to date
py Tools/retro.py check                  # RESULT: OK
```

## 5. 覆盖范围与盲区

- 覆盖：三个前端场景回读今日实测 PASS；建角预览相关检查（武器 / 贴图 / 动作数据）PASS；`run_tests.sh` 的离线前端状态机测试（同日 LXJ-749 实跑）；覆盖矩阵更新；编辑器还原到 `L_Character` + 默认视角 `8950,-6200,3900 yaw 0 pitch -2`（Status: default view yes, windows none）。
- 盲区：
  - 不证明原版客户端运行时行为；B01（键位/镜头）、B06（建角真实绑定/默认值）、B07（真实转移流程）仍 `needs_owner`。
  - 未做 PIE 级 UI 交互/截图（前卡有截图证据）；`creation_weapons_check` 的 PIE 分支需 PIE 运行，本卡只跑编辑态部分。
  - `creation_textures_check` 有 1 个源未提取（`w_face07:w_face_new_01.tif` → skipped=1），faces=15 而非 16，如实记录。
  - `M0.FLOW.ENTER_WORLD` 的 `readback_verified` 是状态机测试 + 前卡 Shipping 真启动观察，**实际地图切换的实机验证未做**。
- 编辑器状态：**保持运行（pid 6088）**，未关闭；关卡 `L_Character`、默认视角、windows none。

## 6. 下一步（候选）

1. **LXJ-751 login_shipping_repack_verify**：Shipping 重烤 + 真启动启动器截 UMG 登录画面（当前 `PACKAGE STALE`；需**关闭编辑器** → 按规则要向 owner 确认后才能关）。
2. **loose_files_diff_2026**：散文件 `Resource/Ini/Data/ServerSet` 2025 vs 2026 只读 diff（收口 UI/数据表 `pending_diff`）。
3. **diff_entries_2026_triage**：543 条 2026 差异条目用途鉴定。
4. **runtime_observation_owner_review**：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
5. M1 起步：19 图准备（数据已在 Map.pak 且探针 5/5 共享一致）；17 图原型单元升级。
