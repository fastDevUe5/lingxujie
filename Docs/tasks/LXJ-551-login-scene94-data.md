# 任务卡：LXJ-551（character · 登录图 94 场景资料表与可复算数据落盘（固定 CN2025 map 94））

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`22a9741`（LXJ-550 交接指针，NEXT-SESSION §592）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把固定 CN2025 的「标题/登录图 94」场景资料落盘为可复算的文本数据 + 只读工具（与 LXJ-526 场景 97 资料卡同一范式）：
新增 `Tools/prepare_login_scene94.py`（`--check` 逐字节复算），产出 `Assets/Map/scene94/94.map.decoded.txt`（CP949→UTF-8 LF）
与 `Assets/Map/scene94/94_scene_layout.json`（11 个源文件 sha256 冻结 + 事实）：
1. `94.map`：BOX_MIN/MAX、`STATIC_MODEL 94.stm`、`HEIGHT_FIELD NA`、6 行 `GX_OBJECT` 全为 `login_mang.chr`
   （5 行零变换 flags 0；1 行 trans `(-497.184357,-222.121735,2000.515503)` scale `(0.659533,1.05413,1.0)` rot 轴 (0,1,0) 角 1.08
   flags 1000002=`0xf4242`）、0 灯/0 触发/0 区。
2. `94.stm`：version 1、2 材质槽 `login_bg.tga` / `login_ch.tif`、2 个 node 候选 `Plane02` / `Plane01`（各 4 pos/4 uv/4 normal）；
   `94.lm` 0 字节、`94.vcl` 32 字节全 `0xff`（只记哈希）。
3. `login_bgall.mod`：4 对象 = camera + camera_target（同名 `Camera01`，原始 NODE_TM 相同：角 1.5708 轴 (-1,0,0) 平移
   `(-8.9345,0,11.7283)`）+ 2 mesh（`Plane02` 4v/2tri、`Plane01` 4v/2tri，原始顶点 bounds/UV/面组 dwMtlIndex）；材质表 2 条：
   「01 - Default」diffuse `login_bg.tga` 无 opacity、「03 - Default」diffuse+opacity `login_ch.tif`；按工程 MOD 导出器既有
   「dwMtlIndex 从表尾计数」口径解析出 `Plane02→login_bg（opaque）`、`Plane01→login_ch（masked）`（原始 group 索引同时记录）。
4. `login_mang.chr/.mod/.anm`：chr 1 模型 `login_mang.MOD` + 1 动作 `login_mang.ANM`；mod：11 对象（10 骨 + 1 mesh `c`）、
   158 顶点 / 208 三角 / 2 面组、1 材质 diffuse+opacity `login_mang.tif`（masked）、physique 158 顶点/171 骨、骨名与 mesh bounds；
   anm：version 1、帧 1..79 @30fps、ticks_per_frame 160、key_frame_step 1、11 块（6 骨 79 旋转键、4 骨 + `c` 0 键）。
5. 贴图事实：`login_bg.dds`（DXT1 1024×1024 mips 9）、`login_ch.tif`（1024×1024 RGBA8，alpha 零 805664 / 满 115729 / 半 127183）、
   `login_mang.tif`（256×256 RGBA8，alpha 零 4897 / 满 60639 / 半 0）；工程现有 `Assets/Moxiang/textures_png/` 对应 PNG：
   `login_bg.png` 1024×1024 RGBA、`login_ch.png` 1024×1024 RGB、`login_mang.png` 256×256 RGB —— 后两者**丢了固定 TIFF 的 alpha**
   （事实记录，供建场景卡决定使用 TIFF alpha 或导出 RGBA PNG）。
6. JSON `open_questions` 记录未证事项：相机/camera_target 原始 NODE_TM 是否被客户端登录场景使用（94.map 无相机字段）、
   5 行零变换 `login_mang` 的运行时含义、材质反转口径、对象 rot/scale 轴向换算、94.map 无灯/无地面/无 HFL。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 592 节（LXJ-550）与第 526 节（LXJ-526 场景 97 资料范式）。
- `Tools/prepare_select_scene97.py`（模板）、`Tools/export_mod_gltf.py`、`Docs/CREATION-SCENE-RESEARCH.md` §1（`InitMap` 表：标题/登录=94）。
- 研究区（只读）：`extracted/Map/94.{map,stm,lm,vcl}`、`login_bgall.mod`、`login_mang.{chr,mod,anm,tif}`、`login_bg.dds`、`login_ch.tif`；
  解析器 `Tools/legacy_maps.py`、`Tools/legacy_scene.py`、`Tools/model_animation_semantics.py`。

## 允许修改

- 新增 `Tools/prepare_login_scene94.py`（纯 Python，只读研究区 + 只读工程 `Assets/Moxiang/textures_png/` 头信息）。
- 新增 `Assets/Map/scene94/94.map.decoded.txt`、`Assets/Map/scene94/94_scene_layout.json`。
- `Saved/scratch/lxj551_*`；文档：`Docs/CREATION-SCENE-RESEARCH.md`（追加本节）、`Docs/CREATION-PLAN.md`、本卡、
  `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons（需要时，用 `py Tools/retro.py add`）。

## 禁止

- 不改 C++/`.h`/关卡/`Content/`/材质/贴图导入/配置/`Assets/Map/log_allowlist.json`；不写研究区；不跑编辑器/PIE/commandlet/`RunGame.ps1`；
- 不宣称未证语义（相机朝向/5 行零变换含义/运行时绑定）；不修改其它场景数据或工具；不动窗口/相机。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Tools/Status.ps1` 记录起始（编辑器/关卡状态原样，不改动）。
2. 写 `Tools/prepare_login_scene94.py`（冻结 11 源哈希，任一不符 exit 1；产出 decoded map 文本 + layout JSON + `--check` 复算）；
   `py Tools/prepare_login_scene94.py` 生成数据，再 `--check` 复核逐字节一致。
3. 独立只读探针（`Saved/scratch/lxj551_probe94.py` 已用）对读：地图对象/材质槽/mesh bounds/alpha 计数/PNG IHDR 颜色类型，
   与 JSON 行一一核对。
4. 文档（CREATION-SCENE-RESEARCH 追加节、CREATION-PLAN、本卡结果）→ 门禁（`preflight.py`、`audit_tooling.sh`、`audit_data.py`、
   `harvest_skill.py --check`、`retro.py check`、`log_scan.sh`）→ 工作提交 → `handoff.py`（spec 带 `session`）。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready
py Tools/prepare_login_scene94.py
# 期望：LOGIN_SCENE94_PREPARE: PASS (94.map 6 objects (1 placed + 5 zero-transform), 94.stm 2 materials / 2 plane nodes, login_bgall.mod 2 meshes 8v 4tri + camera/camera_target, login_mang.mod 158v 208tri 10 bones / anm 79 frames @30fps, no height_field)
py Tools/prepare_login_scene94.py --check
# 期望：同上 PASS 行（逐字节复算 94.map.decoded.txt 与 94_scene_layout.json）
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/audit_data.py
# 期望：skill doc: matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：11 个固定 CN2025 源文件哈希冻结；94.map 全部字段/6 行对象；94.stm 材质表/2 node 候选；login_bgall.mod 对象/材质/面组/bounds/
  camera 原始 NODE_TM；login_mang chr/mod/anm 计数与键；三贴图容器/尺寸/alpha 统计；工程 PNG 尺寸/颜色类型（alpha 丢失事实）；
  可复算 `--check`；文档与门禁。
- 盲区：相机/camera_target NODE_TM 的真实朝向与客户端是否采用（无运行时代码证据）；5 行零变换 `login_mang` 的运行时行为；
  材质 dwMtlIndex 反转口径沿用工程既有导出器规则（未在本文件上实测渲染）；`rotation_4`/scale 轴向换算未在 94 上实测；
  贴图 RGB 与固定 TIFF 的一致性只抽采样（工程转换脚本既有）；未建场景/导入资产/跑 PIE（留给下一张建场景卡）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删检查或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff_lxj551.json`（spec 必须带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`。

## 结果（≤5 行）

- 完成：新增 `Tools/prepare_login_scene94.py`（11 源哈希冻结 + `--check`）→ `LOGIN_SCENE94_PREPARE: PASS (94.map 6 objects (1 placed + 5 zero-transform), 94.stm 2 materials / 2 plane nodes, login_bgall.mod 2 meshes 8v 4tri + camera/camera_target, login_mang.mod 158v 208tri 10 bones / anm 79 frames @30fps, no height_field)`；产出 `Assets/Map/scene94/94.map.decoded.txt`（1020 B）与 `94_scene_layout.json`（18.2 KB）。
- 事实：94.map 6 行 `login_mang.chr` = 5 零变换(flags 0) + 1 摆放(trans `-497.184357,-222.121735,2000.515503` scale `0.659533,1.05413,1.0` rot 轴 (0,1,0) 1.079999 flags 1000002)，0 灯/触发/区、HEIGHT_FIELD NA；94.stm v1 2 材质 `login_bg.tga`/`login_ch.tif` + 2 node Plane02/Plane01；login_bgall.mod camera+camera_target 同名 Camera01 + 2 mesh（Plane02→login_bg opaque、Plane01→login_ch masked，反转 dwMtlIndex 口径）；login_mang.mod 10 骨 + mesh `c` 158v/208tri、anm 79 帧@30fps 6 骨 79 旋转键；贴图 login_ch.tif alpha 零 805664/半 127183/满 115729、login_mang.tif 零 4897/满 60639、login_bg.dds DXT1 1024² mips 9；工程 login_ch.png/login_mang.png 为 RGB 丢 alpha。
- 验收：`--check` 逐字节 PASS；`log_scan RESULT 0`、`preflight ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`；未改 C++/关卡/资产/allowlist，未跑 PIE、未保存关卡；偏差：为只读查看 `L_Login` 现状用 uepy 载入过 `L_Login`（只读列 actors 4：Sun/SkyLight/SkyAtmosphere/HeightFog），已用 `lxj540_restore_view.py` 恢复 `L_CharSelect` 62 actors camera `2624,-1853,156`。
- 盲区：相机 NODE_TM 运行时用法、5 行零变换含义、反转 dwMtlIndex 未在本图渲染实测、轴向换算未在 94 复测；建场景另卡。证据：`Docs/NEXT-SESSION.md` §593 / `Docs/CREATION-SCENE-RESEARCH.md` §48。
