# 任务卡：LXJ-575（character · 左右两边剪拼感：`bukkung_01` 屋顶瓦片也 V 翻错，采到贴图底部绿/金装饰条）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`63b9b32`（owner 2026-12-27 01:14：「左右两边有剪拼感，明显贴图可能相关使用得不对，你还没发现问题」）。

## 唯一目标

左右两侧墙头/屋檐的「剪拼感」：ray 扫描（PIE deproject → 103.stm Möller–Trumbore）命中 sy 620 一带（我们以为的绿带）全部是 **`bukkung_01` Object2165**，UV 是 `u −0.55..2.47`（瓦片平铺）、`v_stm 0.066..0.11`（贴图顶部一排圆瓦当）。当前导出对 bukkung_01 用 `(u,1−v)` → 采到 v 0.89–0.93 = 贴图底部那条绿/粉砖装饰带 → 屋檐发绿、发花；参考 01 的墙檐是灰色瓦+圆瓦当。**把 `bukkung_01` 加进 `RAW_UV_SLUGS`（和 house00/door00/door01 一样 raw STM (u,v)）**，重导该 SM、重建三图、重烤 Shipping、真启动截图：檐口恢复灰瓦 + 瓦当，左右剪拼感消失。
（排除：不是 NODE_TM；不是天幕；wall00 的抹灰面当前 1−v 对；只改这一组。）

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §615/§616
- `Tools/prepare_creation_scene103_arch.py`（`RAW_UV_SLUGS`）
- 证据：`Saved/scratch/t4_rays.json` + `t4_scan.py`/`t4_scan2.py`（ray→group/UV）、`t4_pair_left.png`/`t4_pair_right.png`（OURS vs REF）、`Saved/ReplicaTexture/png/Map/bukkung_01__dds.png`（贴图：顶部灰瓦圆瓦当 / 底部绿粉砖带）

## 允许修改

- `Tools/prepare_creation_scene103_arch.py`（RAW_UV_SLUGS += bukkung_01 + 注释/manifest 文案）
- `Assets/Moxiang/ue_import/creation_scene103_arch/bukkung_01.gltf`、`Assets/Map/scene103/103_arch_colors.json`（prepare 重生成）
- `Saved/scratch/t4_*`、`Saved/Screenshots/LXJ575_*`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、lessons
- 重烤 `Saved/Package/Shipping/**`（0d 流程）

## 禁止

- 不动其它 16 组 UV；不改 NODE_TM/材质/VCL/相机/天幕/UI；不凭猜批量翻。
- 重烤必须 editor_restart close → Package.ps1 -Config Shipping → EditorGuard restart → SetupLayout → L_CharSelect → checks → 真启动截图。

## 执行步骤

1. 认领。
2. `RAW_UV_SLUGS` 加 `bukkung_01`（README/manifest uv 文案同步）；`prepare` 后 diff 只有 `bukkung_01.gltf` + manifest；`--check` PASS。
3. 编辑器内 `--reimport-arch bukkung_01`（或 scratch wrapper）→ build_login / build_select / charmake → 三 check PASS → 干净截图对照参考（檐口灰瓦+瓦当）。
4. 0d 重烤 → 重启 → checks → 真启动 Shipping 截图 `LXJ575_shipping_login_fixed.png` → 关 → 恢复 L_CharSelect。
5. 教训 + handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py                                        # PREFLIGHT: ready
py Tools/prepare_creation_scene103_arch.py --check           # CREATION_SCENE103_ARCH_COLORS_PREPARE: PASS (20 groups 47339v 28803tri ...)
py Tools/check_package_freshness.py                          # PACKAGE FRESH
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py   # LOGIN_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py  # SELECT_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py # CHARMAKE_SCENE: PASS failures=0
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh                          # RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：ray→命中组/UV 数值 + 固定贴图对照 + 参考 01 檐口外观；改后干净/Shipping 截图对照。
- 盲区：只验 L_Login 首屏；其它未见组（wall01/02、store_02 等）未逐组对照；材质/光照盲区同前。

## 止损

两轮无新证据停；改坏回滚 `63b9b32`。

## 交接

- `Docs/NEXT-SESSION.md` 新节 + `py Tools/handoff.py --spec Saved/scratch/lxj575/handoff_spec.json`。

## 结果（≤5 行）

- 提交：`ca82cb2`；验收：`prepare --check PASS`、三 check PASS、`log_scan RESULT: 0`、`PREFLIGHT: ready`、`PACKAGE FRESH`。
- 根因：bukkung_01 瓦片图集 V 倒存储（v_stm 0.066..0.11 灰瓦+圆瓦当），1−v 采到底部绿/粉砖带 → 檐口发绿花；加进 `RAW_UV_SLUGS`，重导该 SM、三图重建、重烤 Shipping 01:22:06。
- 真启动 `LXJ575_shipping_login_fixed.png`：左右墙檐恢复灰瓦+圆瓦当，剪拼感消失。
- 偏差：其余未见组（wall01/02、store_02 等）未逐组对照；材质/光照/树/相机同前。
- 完整证据：`Docs/NEXT-SESSION.md` 第 617 节 / `Saved/Screenshots/LXJ575_*` / `Saved/scratch/t4_*`。
