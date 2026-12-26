# 任务卡：LXJ-571（character · 103 门帖「酒店」与匾额「天安樓」上下颠倒 —— 按固定数据修 UV 并三图重建）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`3ac8191`（LXJ-570 认领；owner 2026-12-26：「招牌和门上的字明显就不对，怎么还没找到根因，改对问题」）。

## 唯一目标

owner 指出的 103 入口两处文字在 L_Login 里上下颠倒：
- 门扇 `MX_LZ_103_DOOR00`（`SM_LZ_103C_103_DOOR00`，固定 STM Object05，4v/2tri，材质 `103_door00.TGA` → `/Game/Moxiang/103_door00`）→ 参考 01 应显示「酒」「店」正向；
- 匾额 `MX_LZ_103_DOOR01`（`SM_LZ_103C_103_DOOR01`，固定 STM `간판`，20v/10tri，材质 `103_door01.TGA` → `/Game/Moxiang/103_door01`）→ 参考 01 应显示「天安樓」正向。

已测事实（本轮）：两张固定贴图（DDS，Map.pak #292/#293）按解码后的原样是上下颠倒的（`103_door00` 的左钻 = 「湿」状倒字，flipV 后为清晰「酒」；`103_door01` 倒字，flipV 后为「天安樓」）；当前导出 `TEXCOORD_0=(u,1−v)` 让门顶采到贴图顶 → 玩家看到倒字（截屏与四种朝向模板相关度：raw 0.595/0.786 vs flipV 0.226/0.351）。`103_daco00` 旗（正确）与 `103_house00`（LXJ-569 已改 raw）证明这是**逐组的贴图存储方向**，不是全局规则。
修复方向：把 `103_door00`、`103_door01` 两组（和 house00 一样）的 `TEXCOORD_0` 改为 raw STM `(u,v)`；重导这两组 SM、重建三图、PIE 截图对照参考 01 的「酒店」「天安樓」正向。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §611（含更正）
- `Tools/prepare_creation_scene103_arch.py`（`RAW_UV_SLUGS` / uv 生成 / manifest）
- `Saved/scratch/lxj571_*.py` 本轮证据脚本与截图

## 允许修改

- `Tools/prepare_creation_scene103_arch.py`（UV 方向表与注释/manifest 文案）
- `Assets/Moxiang/ue_import/creation_scene103_arch/103_door00.gltf`、`103_door01.gltf`（由脚本重生成）与 `Assets/Map/scene103/103_arch_colors.json`
- `Saved/scratch/lxj571_*`、截图 `Saved/Screenshots/LXJ571_*`
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、lessons

## 禁止

- 不按猜翻其它 17 组的 UV；不动 arch 的 VCL/材质/光照/相机/UI；不动灯笼 prop（LXJ-570 另题）。
- 不改 `/Game/Moxiang/103_door00|01` 贴图像素、不改 Replica 贴图、不删旧资产；不静默改阈值。
- 不在 GUI 编辑器批量保存；>12 资产/整图重建走官方 commandlet（关闭 GUI 编辑器时）。

## 执行步骤

1. `py Tools/prepare_creation_scene103_arch.py`：`RAW_UV_SLUGS` 加 `103_door00`,`103_door01`（并同步 uv 文案），`--check` 与 diff 确认只有这两份 glTF + manifest 变。
2. commandlet：删 20 个 `SM_LZ_103C_*` → 默认 builder 重导 → `CHARMAKE_SCENE_BUILD: PASS`；合法 `editor_restart.py` 重启 → `SetupLayout` → `build_select_scene`、`build_login_scene`。
3. 干净 editor viewport / PIE 截图：门帖「酒店」、匾额「天安樓」正向；对照参考 01。
4. 回归 `select/login/charmake_scene_check`、RunTests（如必要）、`log_scan`、`preflight`、`audit_data`；写文档 + handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py
# PREFLIGHT: ready
py Tools/prepare_creation_scene103_arch.py --check
# CREATION_SCENE103_ARCH_COLORS_PREPARE: PASS (20 groups 47339v 28803tri; vcl 47355 records; gltfs 20; matches 103_arch.json)
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py
# LOGIN_SCENE: PASS failures=0 ... arch=20/20 props=36/36 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py
# SELECT_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py
# CHARMAKE_SCENE: PASS failures=0
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading
py Tools/audit_data.py
# skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：固定 STM UV 数值 + 固定 DDS 像素 + UE 读回的 `TEXCOORD_0` + 渲染截屏与四朝向模板的相关度；改后 PIE/editor 截图逐字读「酒店」「天安樓」。
- 盲区：只逐组验证出现文字的 door00/door01（及此前 house00/daco00）；其余 16 组仍沿用 97 的 (u,1−v) 未逐组对照（无文字纹理无法用字形判向）。未逐像素、未打 Shipping。VL/灯光/灯笼另题。

## 止损

同一问题两轮无新证据即停，写卡点报告；改坏回滚到 `3ac8191`。

## 交接

- 完成后写 `Docs/NEXT-SESSION.md` 新节 + `py Tools/handoff.py --spec Saved/scratch/lxj571/handoff_spec.json`；收尾跑 `log_scan` / `preflight` / `audit_tooling`。

## 结果（≤5 行）

- 提交：`ffd557a`；验收：`CREATION_SCENE103_ARCH_COLORS_PREPARE: PASS`、三 scene check PASS、`log_scan RESULT: 0`、`PREFLIGHT: ready`。
- 根因：固定 `103_door00/01.DDS` 是上下颠倒存储（flipV 后「酒店」「天安樓」正向）；(u,1−v) 让倒字原样显示 → 两组改 raw STM (u,v)（同 house00），重导 2 个 SM、重建 select/login。
- 偏差与风险：其余 16 组未逐组对照；右「店」被灯笼簇遮挡是 LXJ-570，另题。
- 完整证据：`Docs/NEXT-SESSION.md` 第 612 节 / `Saved/Screenshots/LXJ571_*` / `Saved/scratch/lxj571_*`。
