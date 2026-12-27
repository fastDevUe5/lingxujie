# 任务卡：LXJ-580（character · 余下 11 个 default_unverified 103 arch UV 组逐组收口）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`fc2690a`（owner 2026-12-27：「继续」）。

## 唯一目标

把 LXJ-579 之后仍 `default_unverified` 的 11 组 103 arch UV 逐组用证据收口：
`103_daco01, 103_floor00, 103_floor01, 103_light00, 103_pillar02, 103_wall01, 103_wall02,
54_nanju_water00, 58_event_wall01, store_02, wall_inn_04`。
每组给出 `raw` 或 `flip_v` 的 `verified` 证据，或写明确切的不可见/判不了原因并保持 `default_unverified`（不猜翻）。
证据 = L_CharSelect / L_Login 的 PIE 真实 line trace（屏幕像素→命中组→UV）→ 固定贴图取样 / 方向特征 → 参考 05 / 01 对照。
若实测某组判反：`RAW_UV_SLUGS` 改该组 → prepare → 重导该组 → 三图重建 → 三 check → audit → 重烤 Shipping → 真启动截图。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` §621（最新）
- `Assets/Map/scene103/103_arch_uv_orientation.json`
- `Tools/audit_arch_uv.py`、`Tools/prepare_creation_scene103_arch.py`（RAW_UV_SLUGS）
- `Saved/scratch/lxj579/*`（trace_pie_caps.py / eval_store02_pie.py / scan_all.py 的办法）
- `Docs/reference/login_flow/05_char_select.png`、`01_server_list.png`

## 允许修改

- `Assets/Map/scene103/103_arch_uv_orientation.json`（逐组证据 / 状态）
- 若实测判反：`Tools/prepare_creation_scene103_arch.py` 的 `RAW_UV_SLUGS` + 重生成 glTF/manifest → 重导该组 SM → 重建三图 → 重烤 `Saved/Package/Shipping/**`
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、lessons、`Saved/scratch/lxj580/*`、`Saved/Screenshots/LXJ580_*`

## 禁止

- 不凭猜改 `default_unverified` 组；没有证据的保持 `default_unverified` 并点名原因；
- 不改几何 / 贴图像素 / 材质图 / 灯光 / 机位 / UI；不改道具 yaw（马朝向另题）、不改 97；
- 不跳过：若改了资产 → 三 check、log_scan、重烤 Shipping、真启动截图；
- 不扩大任务；同一问题两轮没有新证据就停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。

## 执行步骤

1. preflight ready → 写卡 + current.json in_progress → 提交认领。
2. EditorGuard restart（编辑器当前未开）→ SetupLayout → 载入 L_CharSelect → PIE → 1280×722 PIE 截图。
3. L_CharSelect PIE 全屏 deproject（同 `t8_rays` 法）→ 103.stm 全 28803 三角 ray 扫描 → 命中 slug 统计：看 11 组哪些可见。
4. 可见组：hit → (u,v) → 比较 `raw (u,v)` / `flip_v (u,1-v)` 的固定贴图采样与 PIE 截图（同纵横比 1280×722），
   并看贴图方向特征（窗棂/字/纹饰）+ 参考 05 → 判 raw/flip_v 并写登记表。
5. 不可见组：用 AABB 与相机视线判定（遮挡/背向/不在视锥）；必要时用 PIE 相机（仅运行时，不改资产）
   正对一组取独立证据；仍取不到的写明确切原因，保持 `default_unverified`。
6. 若判反：按 LXJ-579 流程改 RAW → prepare → 重导该组 → 三图 rebuild → 三 check → audit → 重烤 Shipping → 真启动截图（0d）。
7. 登记表逐组写证据；audit_arch_uv 计数；log_scan / preflight / audit_data / retro → NEXT-SESSION 新节 → handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py                                        # PREFLIGHT: ready
py Tools/audit_arch_uv.py                                    # ARCH_UV_ORIENTATION: PASS (20/20 recorded; ...) - 每组 verified 或带原因 default_unverified，raw 集 == RAW_UV_SLUGS
py Tools/prepare_creation_scene103_arch.py --check           # CREATION_SCENE103_ARCH_COLORS_PREPARE: PASS (20 groups ...)
py Tools/check_package_freshness.py                          # PACKAGE FRESH
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py   # LOGIN_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py  # SELECT_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py # CHARMAKE_SCENE: PASS failures=0
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh      # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                                       # skill doc : matches FIXED_PAYLOAD_17
py Tools/retro.py check                                      # RESULT: OK
```

（若无资产改动则不需要重烤；一旦改了 glTF/资产，`check_package_freshness.py` 必须 `PACKAGE FRESH`。）

## 覆盖范围与盲区

- 覆盖：L_CharSelect / L_Login PIE 视线的真实 ray 命中与贴图方向证据；登记表逐组状态；门禁计数。
- 盲区：相机外的组（若找不到可见机位）只能记不可见原因，不得声称 verified；不改几何/材质/灯光。

## 止损

同一问题两轮没有新证据就停，写卡点报告；改坏立即回滚 `fc2690a`；不得用改阈值 / 删门禁掩盖。

## 交接

- 完成后：`Docs/NEXT-SESSION.md` 新节（正文先写文件）→ `py Tools/handoff.py --spec Saved/scratch/lxj580/handoff_spec.json`。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`。

## 结果（≤5 行）

- 提交：`@@WORK@@`；11 组逐组收口：10 组实测 flip_v 正确，唯一判反 `58_event_wall01` → raw（CharSelect 主视角 35 hits，Hide-test 归属，近距离 view E/F raw 45.2/flip 81.4，raw closer 6720/7520）。
- 修复：`RAW_UV_SLUGS += 58_event_wall01`，只该 gltf + manifest 文案变；reimport PASS；三图重建 PASS；三 check PASS；`audit_arch_uv PASS (20/20; raw=8; verified=20; default_unverified=0)` 且 `--strict` exit 0。
- 验收：`log_scan RESULT 0`、`PREFLIGHT: ready`、`audit_data matches FIXED_PAYLOAD_17`、重烤 Shipping ucas 11:43:41、`PACKAGE FRESH`、真启动 pid 8568 1456×939 → `LXJ580_shipping_login_fixed.png` 后关闭。
- 教训：L143（1-2px 细线抗锯齿混色污染 UV 判别 → 需近距离/混色检验）、L144（PowerShell→bash 内嵌引号丢参 → 一次 editor_restart 记成 restart）。
- 完整证据：`Docs/NEXT-SESSION.md` §622 / `Saved/scratch/lxj580/*`（cs_scan.json、view_A/B/D/E/F_scan.json、eval_*.json、hide_58_crop.png）。
