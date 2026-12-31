# LXJ-756 报告：前端 UI 文本/路径/atlas 2026 差异（image_msg / image_path / 1.tif / 6.tif）

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-756.md`；原资产修改：`否`（只读两侧 4 个文件；只读 import 研究区 `mhfile_codec.py`）。

## 1. 做了什么

- 新增 `Tools/ui_data_2026_diff.py`（`--write / --check`）：对前端面板用到的 4 个 UI 数据文件读 2025（`moxiang-study\client`）与 2026（`C:\MoyoI\新墨香`）两侧，只读解码并比较：
  - `Image/image_msg.bin`（UI 文本表，GBK）：id 集合、新增/删减/改动清单；**前端 19 个文本 id**（`Assets/UI/login_ui/*.json` 引用的 22/23/24/25/97/170/221/224/267/471/472/473/475/1020/1198/1199/1266/1267/1698）逐一记 2025/2026 值与 status；
  - `Image/image_path.bin`（index→path，UTF-8）：id 集合、改动行、index 201；
  - `Image/2D/1.tif`（`/Game/UI/CharMake/T_CharMakeAtlas` 源，见 `prepare_charmake_atlas.py`）与 `Image/2D/6.tif`（page 201 / `T_LoginCheckbox` 源，见 `prepare_login_ui_n3.py`、`build_login_ui.py`）：未压缩 RGBA8 1024×1024 TIFF 解码后像素比较（不同像素数、占比、sum/mean abs channel diff、max、bbox）。
- 台账 `Assets/OriginalClient/manifests/ui-data-2026-diff.json`；`--check` 重算比对。

## 2. 结果（`UI_DATA_2026: PASS msg_ids=1422->1939 msg_changed=18 path_ids=243->288 path_changed=6 tif_diff_px=1.tif:154778,6.tif:45562`）

### 2.1 `image_msg.bin`
- 2025：1,422 ids → 2026：**1,939 ids**；仅 2025 = 0；仅 2026 = **517**（id 1423–1964 区间）；改动 = **18**（id 102–107、292、867、1204、1354–1362：部分旧值为空、部分文字改写，如 292 旧「强化」→新「宝石强化」、867 "…(P)"→"…(B)"）。
- **前端 19 个文本 id**：18 个 2025/2026 完全相同（账号/密码/登录/取消/连接/退出/服务器列表/服务器名称/二级密码/确认/删除/游戏官网/账号注册/提示两行 等）；**1698「保存账号」仅 2026 有**（2025 无此 id，LXJ-739 已按 2026 基线使用）；changed = 0。
- 编码两侧均为 GBK；version_base 均 20230131。

### 2.2 `image_path.bin`
- 2025：243 idx → 2026：**288 idx**；仅 2026 = 45（id 243–287）；改动 **6 行**：
  - id 138：`item_mall_01s.tif` 尺寸 512×512 → 512×1024；
  - id 141：`item_mall_02m.tif` 尺寸 512×1024 → 1024×1024；
  - id 239 → `Title09.tif`（旧）→ `9.tif`（2026）；id 240 → `title_my_12.tif` → `Title09.tif`；id 241 → `title_my_13.tif` → `title_my_12.tif`；id 242 旧为空行 → `title_my_13.tif`（标题图序号整体顺移）；
  - index 201 两侧相同：`./image/2D/6.tif  1024 1024 202`。
- 编码两侧均为 UTF-8；version_base 均 20230131。

### 2.3 atlas 像素差（1024×1024 RGBA8 未压缩 TIFF）

| 文件 | 字节 25→26 | 不同像素 | 占比 | mean abs channel | max channel-sum | bbox |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `1.tif`（T_CharMakeAtlas 源） | 4,234,708 → 4,236,772 | **154,778** / 1,048,576 | 14.76% | 8.36 | 1020 | (0,0)–(1023,1023) 全图 |
| `6.tif`（page 201 / T_LoginCheckbox 源） | 4,242,436 → 4,243,208 | **45,562** / 1,048,576 | 4.35% | 145.45 | 778 | (0,67)–(1023,1001) |

- `1.tif`：sha 2025 `5b560d79…` → 2026 `ab650b69…`；差异散布全图（均值差小 8.36）。
- `6.tif`：sha 2025 `47d0bd0f…` → 2026 `83565e96…`；差异集中在较大区域（均值差 145.45 很大）。

**当前实现用的源（事实）**：`T_CharMakeAtlas` 取 2025 `1.tif`（`prepare_charmake_atlas.py`）、`T_LoginCheckbox` 取 2025 `6.tif` 的 (751,0)-(769,36)（`prepare_login_ui_n3.py` / `build_login_ui.py`）；登录框脚本用 2026 的 `IDDlg_N3.bin`（LXJ-739）。**是否按 2026 重取 1.tif/6.tif/文本，本卡不决定**（留给后续卡）。

## 3. 覆盖矩阵更新

- `baseline.ui_data` 路径 + `Tools/replica_coverage.py` 渲染行。
- 新增单元 **`X.DIFF.UI_DATA`**（`readback_verified`，verify `py Tools/ui_data_2026_diff.py --check`，expect `UI_DATA_2026: PASS msg_ids=1422->1939 msg_changed=18 path_ids=243->288 path_changed=6 tif_diff_px=1.tif:154778,6.tif:45562`）。
- `M0.FRONT.PANELS` notes 补记 LXJ-756 摘要。
- `Docs/REPLICA-COVERAGE.md` 重生成：`REPLICA_COVERAGE: PASS units=38 m0=8 m1=10 m2=2 m3=7 x=11 unverified_claims=0` / `STATUS: not_started=5 extracted=3 implemented=8 readback_verified=20 original_verified=0 blocked=2`。
- 计划 §1 / §7 同步。

## 4. 怎么验证的

```bash
py Tools/ui_data_2026_diff.py --write
# -> UI_DATA_2026: WROTE Assets/OriginalClient/manifests/ui-data-2026-diff.json
#    UI_DATA_2026: PASS msg_ids=1422->1939 msg_changed=18 path_ids=243->288 path_changed=6 tif_diff_px=1.tif:154778,6.tif:45562
py Tools/ui_data_2026_diff.py --check
# -> UI_DATA_2026: PASS msg_ids=1422->1939 msg_changed=18 path_ids=243->288 path_changed=6 tif_diff_px=1.tif:154778,6.tif:45562
py Tools/replica_coverage.py --write && py Tools/replica_coverage.py --check
# -> REPLICA_COVERAGE: PASS units=38 m0=8 m1=10 m2=2 m3=7 x=11 unverified_claims=0
#    STATUS: not_started=5 extracted=3 implemented=8 readback_verified=20 original_verified=0 blocked=2
py Tools/c03_tables_2026_diff.py --check   # C03_TABLES_2026: PASS tables=22 decoded=22 blocked=0 rows_2025=140878 rows_2026=145997 rows_common=107515
py Tools/unit_baseline_reconcile.py --check # UNIT_BASELINE_2026: PASS units=9 identical=2 differs=7 unverified=0
py Tools/audit_original_client_plan.py     # ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/preflight.py                      # PREFLIGHT: ready
bash Tools/audit_tooling.sh                # RESULT: clean
bash Tools/log_scan.sh                     # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                     # skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 仍在，非本卡引入）
py Tools/retro.py check                    # RESULT: OK
py Tools/harvest_skill.py --check          # class register is up to date
```

## 5. 覆盖范围与盲区

- 覆盖：4 个 UI 数据的 2025/2026 逐项差异（文本表 ids/改/增 + 前端 19 文本 id 逐一；路径表 ids/改/增 + index 201；两张 atlas 像素差统计）；`--check` 可复算。
- 盲区：
  - 只记差异事实，**不解释原因或对界面显示的影响**（未运行客户端）；**未按 2026 重取** atlas/文本（由后续卡决定）；
  - 未逐区域核对前端实际用到的 atlas 矩形（如登录框 (702,0)-(899,150)）在 2026 图里的差异；
  - `image_msg` 18 条改动的语义/出现在哪个窗口未查；`image_path` 239–242 顺移对引用方的影响未查；
  - 编码按 utf-8→gbk→cp949 严格尝试；未做编码异常分析。

## 6. 下一步（候选）

1. **map19_rebuild**：M1.MAP19.SCENE not_started；LXJ-748 探针 19.* 共享一致 → 用 17 图流程开始 19 图（玉门关）。
2. **runtime_observation_owner_review**：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
3. **research_unblock_supply**：研究区 dispatch blocked 的 effect_content / ui_layout_events / data_tables / network_protocol 排解阻计划。
4. **ui_atlas_2026_reextract_apply**：决定并执行 1.tif/6.tif/text 是否按 2026 重取（涉及 T_CharMakeAtlas、T_LoginCheckbox、image_msg 文本）。
5. **c03_tables_2026_downstream**：22 张 2026 表接入下游目录/玩法。
