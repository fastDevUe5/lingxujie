# 任务卡：LXJ-569（character · 103 arch 的 V 翻转是错的：顶部「橙球灯笼倒」实为屋顶瓦件采样到橙木区）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`0cb137f`（LXJ-568 后；owner：「还是不对，请继续改进。灯笼好像倒了，错得很离谱」）。

## 唯一目标

修 103 三个前端场景（L_CharMake/L_CharSelect/L_Login）的 arch **UV 上下翻转**：
1. 证据：登录截图 `LXJ568_login_baked.png` 屋檐顶一排橙球（VCL 前 `LXJ564…` 也在）。PIE deproject viewport (598,165)
   → ray 与 103.stm 全 28,803 三角形求交（world=(x,−z,y)；STM 的 y=高度、z=深度）→ 命中 **Object2204/Object2218 @ 103_house00**；
   该点 STM UV (0.77,0.86) 在原始 `103_house00.dds`/工程 PNG 是 **灰瓦 (172,159,156)**，而 glTF 当前的
   `(u,1−v)` 采样是 **橙木 (132,65,16)**。→ 103 的 UV 应 **原样 (u,v)，不能翻 V**；97 `prepare_select_scene97_arch.py`
   的 `1−v` 是 97 的已接受约定，照搬到 103 是错的。
2. 工程 `Tools/prepare_creation_scene103_arch.py` 改 `TEXCOORD_0=(u,v)`（注释/manifest uv 说明同步）；重导 20 个
   `SM_LZ_103C_<SLUG>`（本次**不动顶点色/材质/机位/几何**，只换 UV）。
3. 三图重建/读回 PASS、三个 scene check PASS、PIE 截图（屋檐灰瓦回来、红灯笼正挂、酒旗仍对）、tests/门禁。

## 允许修改

- `Tools/prepare_creation_scene103_arch.py`（uv 一行 + 注释/manifest 文案）；`Assets/Moxiang/ue_import/creation_scene103_arch/*.gltf`（仅 TEXCOORD_0）、`Assets/Map/scene103/103_arch_colors.json`。
- `Tools/build_creation_scene.py`（本轮加的 `--reimport-arch <slug>` / `--reimport-all-arch` 及 pilot 用临时路径；不改变光/材质）。
- Docs（任务卡、CREATION-SCENE-RESEARCH §59、NEXT-SESSION §611、SCENE-ARCHITECTURE 如需）、lessons。
- `Saved/scratch/lxj569_*`、`Saved/Screenshots/LXJ569_*`。

## 禁止

- 不改 VCL 颜色/材质图/灯光/几何数值/机位/UI；不删旧 `SM_LZ_103_*`（保留）；不改 97 的 exporter。
- 不掩盖：UV 不能恢复灰瓦就回退（见止损）。

## 执行步骤

1. preflight ready → 写卡 + current.json in_progress + commit 认领。
2. 改 exporter `uvs.append([u, v])` + manifest uv 文案；重新生成/--check（数值 totals 不变）。
3. 单组 pilot：`--reimport-arch 103_house00`（删旧 SM → glTF 新 UV 重导），build_login_scene，PIE 截图
   `LXJ569_login_uvfix_house00.png` → 灰瓦/红灯笼 → PASS 证据。
4. 全量：关闭 GUI（`editor_restart.py --action close --reason "LXJ-569 commandlet: reimport 20 103 arch glTFs after UV-v fix"`）→ 官方 pythonscript commandlet
   （scratch wrapper：删 20 `SM_LZ_103C_*` 后 runpy builder 默认建 L_CharMake）→ `CHARMAKE_SCENE_BUILD: PASS` →
   EditorGuard restart → SetupLayout → `lxj540_restore_view` → `build_select_scene.py` PASS → `build_login_scene.py` PASS。
5. 三 scene check PASS（含 568 的 arch 断言）+ `lxj568_colored_assets_check.py` PASS；PIE 三图新截图
   `LXJ569_charmake.png`/`LXJ569_login.png`/`LXJ569_select.png`（对比原 07/01/05）。
6. 回归 RunTests/log_scan/preflight/audit_* /harvest/retro；恢复 L_CharSelect；docs + handoff。

## 验收命令与期望

```bash
py Tools/preflight.py                                                        # PREFLIGHT: ready
py Tools/prepare_creation_scene103_arch.py --check                           # CREATION_SCENE103_ARCH_COLORS_PREPARE: PASS (20 groups 47339v 28803tri; vcl 47355 records; gltfs 20; matches 103_arch.json)
bash Tools/uepy.sh Tools/select_scene_check.py                              # SELECT_SCENE: PASS failures=0 ... actors=62
bash Tools/uepy.sh Tools/login_scene_check.py                               # LOGIN_SCENE: PASS failures=0 ... actors=62
bash Tools/uepy.sh Tools/charmake_scene_check.py                            # CHARMAKE_SCENE: PASS failures=0
bash Tools/uepy.sh Saved/scratch/lxj568_colored_assets_check.py             # LXJ568_COLORED_ARCH: PASS colored=12 whitedropped=8 parents=20/20
powershell -ExecutionPolicy Bypass -File Tools/RunTests.ps1                  # completed=23 failed=0 / ALL TESTS PASSED
bash Tools/log_scan.sh                                                       # RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：UV 证据（射线-三角形→命中 103_house00→两种采样色）；20 组 TEXCOORD_0 有没有翻的 manifest/glTF `--check`；
  house00 单组 PIE 前后（橙球→灰瓦+红灯笼）；全量重导后三图 check+PIE。
- 盲区：只证明 house00 屋瓦这一处；其余 19 组随同一规则 (u,v) 改，用 check/截图看回归；原 97 是否有同样 UV 错未查（不在本卡范围）。
  VCL 的 VL 动态对象光照盲区同 568（daylight 暂留只照角色/道具），未打 Shipping。

## 止损

若 raw UV 后三图出现整体更差（例如某贴图是镜像/上下错）→ 立即回滚 exporter/gltf 到 LXJ-568 状态（git checkout）并出 README 报告，不再瞎调。
一次只改 UV；不改 VCL/灯/机位。

## 交接

结果 ≤5 行 + `Docs/NEXT-SESSION.md` §611；`handoff.py` spec `Saved/scratch/lxj569/handoff_spec.json`。

## 结果（≤5 行）

- 根因：`103_house00` 的 V 翻错。PIE 采样屋顶橙球像素→deproject→ray-tri → `Object2204/2218@103_house00`；该点 STM `(u,v)=(0.77,0.86)` 在固定 DDS/工程 PNG 是**灰瓦 (172,159,156)**，而 97 的 `(u,1−v)` 采样到**橙木 (132,65,16)**。→「灯笼倒了」= 屋顶瓦件采到橙木块的错位，不是灯倒。
- 修复：`Tools/prepare_creation_scene103_arch.py` 增 `RAW_UV_SLUGS={"103_house00"}`（仅该组用 raw `(u,v)`，其余 19 组保留 97 的 `(u,1−v)`，因为 raw 全组试过：daco00 的酒旗从白「酒」变绿叶、顶上也多出橙灯串）；重生成后 diff 只有 `103_house00.gltf` + `103_arch_colors.json` 的 uv 文案；builder 增 `--reimport-arch <slug>`；commandlet 删 20 SM 重导 + 重建三图 PASS。
- 验证：`prepare --check` PASS；单组 raw house00 pilot 截图灰瓦回来；最终 `LXJ569_login_final3.png`（灰瓦+白「酒」+正常灯）；三 scene check PASS（含 568 的 baked/vertexcolor 断言）；`RunTests` 23/23，log_scan 0，preflight ready。
- 盲区：只对 house00（raw 对）与 daco00（1−v 对）做了像素级验证；其余 18 组保留 97 约定（未逐组对照）。daylight/VL 光照盲区同 568；未打 Shipping。证据 `Docs/NEXT-SESSION.md` §611。
