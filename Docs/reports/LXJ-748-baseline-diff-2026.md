# LXJ-748 报告：2026 已装版 vs CN2025 全 7 包只读逐条基线差异台账

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-748.md`；原资产修改：`否`（只读 `rb` 打开两侧 pak，未写任何原包）。

## 1. 做了什么

- 新增 `Tools/baseline_diff_2026.py`（复用 `Tools/read_2026_pak.py::scan(..., lambda n: True)` 与 `hash_whole_file`）：
  - 对 2026 已装版 `C:\MoyoI\新墨香\*.pak`（7 包）与 CN2025 固定源 `C:\Users\tk\Desktop\moxiang-study\client\*.pak`（7 包）**全量**重算：包级 SHA-256/大小、每条条目名 + 载荷大小 + 载荷 SHA-256；
  - 输出 `Assets/OriginalClient/manifests/baseline-diff-2026.json`（确定性：按名排序、无时间戳）：每包 `pak_2025/pak_2026`、`entries_2025/2026`、`shared/shared_equal/shared_diff`、`only_in_2025`、`only_in_2026`（名/大小/载荷 SHA-256）、`totals`、`only_in_2026_by_ext`、两侧版本；
  - 子命令：`--write` 生成台账、`--check` 校验台账内部一致（默认，不读 pak）、`--verify` 重读两侧 pak 复算并与台账比对。遇到 `PermissionError` 输出 `BASELINE_DIFF_2026: BLOCKED`（exit 3），不绕过；pak 内重名即报错（本次 0 重名）。
- 版本读回（只读）：2026 `MHVerInfo.ver` = `CNMX26122301 15090101`；2025 = `CNMX24102402 15090101`。

## 2. 逐包结果（`--write` 重算）

| pak | 2025 条目 | 2026 条目 | 共享 | 共享一致 | 共享不同 | 仅 2025 | 仅 2026 | 包级 SHA 2025 → 2026 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `Map.pak` | 4,381 | 4,498 | 4,381 | 4,381 | 0 | 0 | **117** | `35ef6454…` → `58619891…` |
| `Effect.pak` | 1,729 | 1,729 | 1,729 | 1,729 | 0 | 0 | 0 | `8e434b3e…` → `4a2ba2a8…`（文件不同、条目全同） |
| `NPC.pak` | 422 | 422 | 422 | 422 | 0 | 0 | 0 | `21732dfc…` = `21732dfc…` |
| `Titan.pak` | 264 | 264 | 264 | 264 | 0 | 0 | 0 | `ccfed816…` = `ccfed816…` |
| `monster.pak` | 3,235 | 3,258 | 3,235 | 3,235 | 0 | 0 | **23** | `159d11eb…` → `b8f35a46…` |
| `Character.pak` | 7,102 | 7,488 | 7,102 | 7,102 | 0 | 0 | **386** | `897042b8…` → `ea9d7ec7…` |
| `Pet.pak` | 619 | 636 | 619 | 619 | 0 | 0 | **17** | `15472cc7…` → `ad823834…` |
| **合计** | **17,752** | **18,295** | **17,752** | **17,752** | **0** | **0** | **543** | — |

- 结论（`原版事实（只读）`）：**两侧共享的 17,752 条载荷逐字节一致（0 不同），2025 没有 2026 缺失的条目**。2026 已装版 = 2025 全部内容 + 543 条新增。
- 543 条 2026 差异条目按扩展名：`mod` 311、`tga` 176、`anm` 25、`chx` 16、`tif` 13、`map` 2。
  - `Map.pak` 117：`xmas*` / `1_xmas_roof_warm.map` / `17_xmas_roof_warm.map`（与 LXJ-743 §9 一致）。
  - `Character.pak` 386：`costume_wing_48.*`、`costume_wing_50.*`、`costume_wing_51.*` 等。
  - `monster.pak` 23：`m000.chx`、`m000.mod`、`m000_jol.tga`、`m001.chx`、`m002.mod`、`m003_attack_01.anm` 等。
  - `Pet.pak` 17：`p034.*`、`p035.*`、`p036.*` 等。
  - 完整清单见台账 `paks[].only_in_2026`（名 / 大小 / 载荷 SHA-256）。
- 观察：`Effect.pak` 文件级 SHA 两侧不同，但 1,729 条条目载荷逐条一致（差异在容器布局/顺序层，**原因未查明**，不影响逐条等价结论）；`NPC.pak`、`Titan.pak` 整文件字节一致。

## 3. 覆盖矩阵更新（探针 → 单元 `baseline_2026`）

用 `Saved/AgentScratch/lxj748_probe.py`（读两侧全量清单 + 与新台账交叉核对 `only_2026` 集合一致：543=543）对单元点名的原版条目做探针：

| 单元 | 探针条目 | 结果 | `baseline_2026` |
| --- | --- | --- | --- |
| `M0.CHARMAKE.PREVIEW` | `man.chx`、`woman.chx`、`m_body01/m_hair01/m_face01/m_hand01/m_shoes01/m_hair08/m_face08.mod` | 9/9 共享逐字节一致（Character.pak） | `pending_diff → identical` |
| `M1.MAP17.PLAYER` | `man.chx`、`woman.chx`、`m_hair01.mod`、`m_face01.mod` | 4/4 共享一致 | `pending_diff → identical` |
| `M1.MAP17.ANIM` | `stand_default.anm`（Titan.pak）、`w002.anm`、`w003.anm`、`w_gum_01.anm`（Character.pak） | 4/4 共享一致 | `pending_diff → identical` |
| `X.PIPELINE.P1` | `boss01.chx`（monster.pak） | 1/1 共享一致 | `pending_diff → identical` |
| `M0.LOGIN.SCENE` / `M1.MAP17.SCENE` / `M1.MAP19.SCENE` | `103.*`+`58_event_wall01.dds`、`17.*`、`19.stm/map/hfl/vcl/vch` | 6/6、5/5、5/5 共享一致 | 已 `identical`（补证据） |
| `M0.SELECT.SCENE` | — | **修正**：L_CharSelect 自 LXJ-540 起用 103 客栈室内（97 场景退役），原矩阵写“97 场景”已改 | `identical` |
| `M3.EFFECTS` / `M3.NPC.SHOPS` / `M3.PET.TITAN` / `M3.CHARACTERS.ALL` | 数据域整体 | Effect.pak 全同；NPC.pak 全同；Pet +17、Character +386 仅 2026 | Effect 保持 `identical`；其余 `pending_diff`（2026 独有条目/数据表未 diff） |

覆盖矩阵变化：`X.BASELINE.DIFF` `extracted → readback_verified`（verify `py Tools/baseline_diff_2026.py --check`，expect `BASELINE_DIFF_2026: PASS paks=7 shared=17752 shared_equal=17752 shared_diff=0 only_2025=0 only_2026=543 entries_2026=18295`）；状态分布：`readback_verified 8→9`、`extracted 4→3`（合计 33 不变）。`Docs/REPLICA-COVERAGE.md` 已由 `Tools/replica_coverage.py --write` 重新生成。

## 4. 怎么验证的

```bash
py Tools/baseline_diff_2026.py --write
# -> BASELINE_DIFF_2026: WROTE Assets/OriginalClient/manifests/baseline-diff-2026.json
#    BASELINE_DIFF_2026: PASS paks=7 shared=17752 shared_equal=17752 shared_diff=0 only_2025=0 only_2026=543 entries_2026=18295
py Tools/baseline_diff_2026.py --check
# -> BASELINE_DIFF_2026: PASS paks=7 shared=17752 shared_equal=17752 shared_diff=0 only_2025=0 only_2026=543 entries_2026=18295
py Tools/baseline_diff_2026.py --verify
# -> BASELINE_DIFF_2026: VERIFY PASS paks=7 shared=17752 shared_equal=17752 shared_diff=0 only_2025=0 only_2026=543 entries_2026=18295 (re-read paks match the ledger)
py Tools/replica_coverage.py --write && py Tools/replica_coverage.py --check
# -> REPLICA_COVERAGE: PASS units=33 m0=8 m1=10 m2=2 m3=7 x=6 unverified_claims=0
#    STATUS: not_started=5 extracted=3 implemented=14 readback_verified=9 original_verified=0 blocked=2
py Tools/audit_original_client_plan.py      # ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/preflight.py                       # PREFLIGHT: ready
bash Tools/audit_tooling.sh                 # RESULT: clean
bash Tools/log_scan.sh                      # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                      # skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 仍在，非本卡引入）
py Tools/harvest_skill.py --check           # class register is up to date
py Tools/retro.py check                     # RESULT: OK
```

## 5. 覆盖范围与盲区

- 覆盖：7 个 pak 的全部 17,752 共享条目 + 543 仅 2026 条目的载荷 SHA-256 与包级哈希（--write/--verify 两次独立重算一致）；台账与 543 条 `only_in_2026` 清单入库（`Assets/OriginalClient/manifests/baseline-diff-2026.json`，109 KB）。
- 盲区：
  - 散文件（`Resource/`、`Ini/`、`Data/`、`ServerSet/`、根目录 exe/dll 等）未做 2025/2026 diff（UI 数据表、配置来源仍是 `pending_diff` 的根源）；
  - 543 条 2026 差异条目的**用途**未逐条鉴定（只知道清单/大小/哈希）；
  - `Effect.pak` 文件级哈希差异的原因未查明（条目载荷全同）；
  - 未运行客户端、未联网；未声称任何运行时行为。
- 下一步（候选见 `current.json.next_candidates`）：LXJ-749 旧静态门漂移处理；LXJ-750 M0 单元 verify 补齐；LXJ-751 Shipping 重烤；owner 审阅运行时观察清单；之后可做散文件 2025/2026 diff（把 UI/数据表的 `pending_diff` 收口）与 2026 差异条目用途鉴定。
