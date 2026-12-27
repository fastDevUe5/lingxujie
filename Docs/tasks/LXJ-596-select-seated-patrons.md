# 任务卡：LXJ-596（character）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`character`；基线提交：`bb6c79e`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 与报告路径。

## 唯一目标

在 `L_CharSelect`（103 客栈左房）中常驻 4 名就座客人（原作为 4 名已创建角色在桌边等候），使用实测的玩家坐姿动画与原版 CN2025 创建角色骨架；选择角色面板/空位/已提交角色逻辑不被破坏，并在 PIE 中直接目视四人姿态正确。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（LXJ-595）
- `Source/LingXuJie/LXJFrontEndModes.cpp`（选角角色实现与 `SpawnPart`）
- `Docs/CHARACTER-ASSETS.md`（man.chx/woman.chx、默认蓝袍 23000）
- `Tools/export_creation_parts.py`、`Tools/build_creation_parts.py`、`Tools/select_scene_check.py`
- `Docs/reference/login_flow/05_char_select.png`

## 允许修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`、`Config/DefaultGame.ini`
- `Tools/prepare_seated_anims.py`、`Tools/build_seated_anims.py` 与相关文档
- `Saved/AgentScratch/` 临时探针；`Content/` 生成资产（`Seated/AnimCN` 等，不入库）

## 禁止

- 不修改 103 场景静态资产/UV、创建场景相机或站位（LXJ-595 基线保留）。
- 不把参考里的金甲/黄衣/橘裤宣称为已有资产；用现有 creation base 默认装 + 发型/脸型/性别组合，并如实说明差异。
- 不使用与 creation base 骨架不匹配的 `SK_AllMale`/legacy 导出动画；不新增非官方蓝图玩法。
- 不修改研究区或人的文件；不违反编辑器布局/视角规则。

## 执行步骤

1. 从固定 CN2025 `Character.pak` 抽取实测坐姿玩家动作：`m290/m294/m298/m136`、`w290/w294`；以 `export_creation_parts.EXPORTER` 按男女 profile 的 base parts、rig（`m_body01`/`w_hair01`）与 centre 导出 glTF。
2. 用 `unreal.InterchangeGenericAssetsPipeline` 的 `import_only_animations` + 指定现有 `SK_CreationBase_Skeleton`/`SK_CreationBaseW_Skeleton` 导入 6 条 AnimSequence 到 `/Game/Moxiang/Skeletal/Seated/AnimCN`；`Config/DefaultGame.ini` 添加 `AlwaysCook` 目录。
3. 在 `LXJFrontEndModes.cpp` 新增 `SELECT_GUEST_SPECS[]`（4 个蓝布凳中心/各自桌心/性别发型脸型/ActorZ/ClipPath），`SpawnSelectGuests` 以 `SpawnPart` 创建 base+hair+face（独立 `SelectGuest*` tag，不进入 SelectChar 清理/计数），在 `SpawnSelectCharacter` 开头调用。
4. 重建/重启后用 PIE 默认 `L_CharSelect` 相机确认真实 4 人就座画面（不是旧测试相机）；检查日志无绑定错误；保存截图。
5. 清理错误测试资产（SeatedTest、legacy 全模型旧动画）；确保最终只保留 AnimCN 正确序列。跑场景检查/日志/文档门禁/preflight；Shipping 重烤并核对新鲜度。
6. 写 NEXT-SESSION、提交工作与 handoff 指针。

## 验收命令与期望

```bash
py Tools/prepare_seated_anims.py
# SEATED_ANIMS: PASS
bash Tools/uepy.sh Tools/build_seated_anims.py
# SEATED_IMPORT: PASS expected=6 missing=[] wrong_skeleton=[]
bash Tools/uepy.sh Tools/select_scene_check.py
# SELECT_SCENE: PASS failures=0
bash Tools/log_scan.sh
# RESULT: 0
py Tools/preflight.py
# PREFLIGHT: ready
```

PIE 日志（`Saved/Logs/LingXuJie.log`）期望：
- 4 条 `[LingXuJie] SELECT: guest spawn sex=... clip=/Game/Moxiang/Skeletal/Seated/AnimCN/...`
- 无 `face/hair/base missing` 与无 `Bip01-Ponytail` 导入告警（若导入告警仅出现在导入日志，需说明）。

## 覆盖范围与盲区

- 覆盖：L_CharSelect 中 4 名坐姿 guest 的生成/动画播放/朝向/坐具位置；空角色存档下也显示；已有选择角色不被计数/清理；Shipping 打包包含 AnimCN。
- 盲区：默认创建装全为蓝袍/布鞋，与原作 05 的黄衣/金甲/橘裤服装差异未复刻（需额外装备外观资产）；原作 4 人姿态并非全部同一坐姿，当前用最接近的 m290/m294/m298/w290；UI 右侧面板中槽位文字/风格不在本轮；真实 Shipping 内由于登录点击输入通道限制未直接目视（以 PIE 与同关卡 `-game` 直接目视为准）。

## 止损

- 动画绑定扭曲同一现象连续两轮未收敛就停止继续换参数；本轮根因为骨架不匹配，已用 rig 匹配后的离线渲染 + 引擎 PIE 双重验证。

## 交接

- 写 `Docs/NEXT-SESSION.md` 新节、更新本卡与 `Docs/workflow/current.json`，工作提交后用 `py Tools/handoff.py --spec Saved/scratch/handoff_lxj596.json` 做指针提交；未提交不算完成。

## 结果（≤5 行）

- 提交：本轮 LXJ-596 工作提交 + handoff 指针提交；验收：`SEATED_ANIMS: PASS`、`SEATED_IMPORT: PASS expected=6 missing=[] wrong_skeleton=[]`、`SELECT_SCENE: PASS failures=0`、`log_scan RESULT: 0`、`PREFLIGHT: ready`。
- 新增：`SpawnSelectGuests` 在 L_CharSelect 默认场景常驻 4 名 `SelectGuest` 就座角色，独立于 5 个选择槽位；使用 CN2025 创建骨架导出的 `m290/m294/m298/w290` 实测坐姿和默认蓝袍/发型/脸型组合。
- 根因：legacy `23000,m_hand01,27000` 导出的同一动作绑到 `SK_CreationBase` 会炸开；改为按 profile `--rig m_body01/w_hair01` 导出并导入现有 `SK_CreationBase_Skeleton`/`SK_CreationBaseW_Skeleton` 后正常。Live Coding 不刷新静态 ClipPath 表，最终由完整链接/重启验证。
- 证据：PIE 默认机位截图 `Saved/Screenshots/LXJ596_pie_select_guests_final.png`；日志四条 `SELECT: guest spawn ... AnimCN/...`；Shipping 重烤 exit 0、`PACKAGE FRESH`（19:52:41 vs 输入 19:49:53）；编辑器恢复 `L_ReplicaMap17` 默认视角。
- 偏差：4 人皆默认蓝袍（原作黄衣/金甲/橘裤未导入）、坐姿/座位为近似；真实 Shipping 内选角界面未直接目视（登录窗口点击输入通道限制），完整证据见 `Docs/NEXT-SESSION.md` 最新节。
