# 任务卡：LXJ-741（original_client_alignment）

> 状态：`done`；scope：`original_client_alignment`；基线提交：`88b9bbc4`。
> 原资产修改：`否`（只从研究区固定源 TIF 只读生成工程侧 RGBA PNG 并导入新客户端 Texture2D/材质；未修改原版载荷、未造替身；受改的地面/材质均为新客户端侧资产）。
> **更正（2026-12-31 01:00，DECISIONS D40）**：B 项“固定源 103 没有石路缘/台阶”是误判——固定源 `103.stm` 的 `58_event_wall01` 就是两条路缘石+石墩，早已导入并显示为 `MX_LZ_58_EVENT_WALL01`；见 `Docs/reports/LXJ-743-2026-supplement-policy.md` §7。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行** + 指向 NEXT-SESSION 节号与报告文件；完整证据写报告 `Docs/reports/LXJ-741-login-ground-and-sign.md`。

## 唯一目标

修复 owner 对 Shipping 版 L_Login（103 室外天安楼）报告的两处复刻缺陷并对照原作参考截图验收：① 左下角酒旗酒牌出现黑框（固定源 103_daco00 的 alpha 在导入时丢失，arch 材质不采样 alpha）→ 按 UE5 官方 Masked 做法修，并按 0e 全类审计 20 组 arch 的 alpha；② 前景缺少参考中的浅灰石路缘/台阶与浅色石板地面、我方地面偏橙偏暗、酒牌相对参考偏移 → 查明固定源依据（103.stm/103.map/103.hfl 地面/GroundTile 材质/登录相机）并修正。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` §783/§784
- `Saved/AgentScratch/lxj741_findings.md`
- `Tools/build_creation_scene.py`（L62-74 相机、L327-360 texture_for_slug、L473-605 arch 材质与 MIC、L1022-1041 build_terrain、L1266-1308 build_login_camera、L1332-1431 main/--login）

## 允许修改

- `Tools/build_creation_scene.py`（材质/纹理/地面/相机/光照的构建逻辑）、`Tools/build_moxiang_map.py`（仅在需要共享导入辅助时）、`Assets/Moxiang/textures_png/103_daco00.png`（从研究区固定源 TIF 生成 RGBA PNG）、新增的导入/审计临时脚本放 `Saved/AgentScratch/`。
- `Docs/tasks/LXJ-741-login-ground-and-sign.md`、`Docs/reports/LXJ-741-login-ground-and-sign.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/DECISIONS.md`、`Docs/UE5-Gotchas.md`。
- 编辑器内重建产物 `Content/Moxiang/*`、`Content/Maps/L_Login.umap`（不入库，由构建脚本重建）。

## 禁止

- 不启动原客户端、不联网、不做 B01–B10；不擅自关闭/重启编辑器；不改窗口尺寸/位置；研究区 `C:\Users\tk\Desktop\moxiang-study` 只读（研究→工程单向）。
- 不扩大任务到登录 UI 布局（LXJ-739 已验证）；不改已验证的 103 arch UV/材质基线数值（除非固定源证据支撑）；不删旧资产、不做「像不像原作不是验收标准」的削弱。
- 同一问题两轮没有新证据就停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。
- 批量资产：超过 pilot 规模的全量导入/保存不得在 GUI 编辑器里做，走官方 commandlet。

## 执行步骤

1. 修 A：从研究区固定源 `103_daco00.tif` 生成带 alpha 的 RGBA PNG 覆盖工程 `Assets/Moxiang/textures_png/103_daco00.png`（保留 RGB 内容、alpha 取固定源）；在编辑器内重新导入 Texture2D（sRGB/TC_DEFAULT/TEXTUREGROUP_WORLD 按现有约定，保留 alpha）；新增 `M_LZ_103C_ARCH_BakedMasked`（BlendMode Masked + OpacityMask 接 BaseTex alpha，Unlit two-sided 同 master 图），把 103_daco00 的 MIC 指向它；按 0e 全类审计 20 组 arch 固定源 TIF 的 alpha，`T_LZ_103_*`/MIC 同步。
2. 查清并修 B：从固定源（103.stm 对象、103.map 图层、103.hfl、地形 obj）确认参考中石路缘/台阶与浅色石板地的来源对象/图层，以及我方地面偏橙偏暗的原因（GroundTile 材质是否应 unlit/texture×shade；日光/天光/后处理）；必要时用官方材质节点修正并重建 L_Login。相机 LOGIN_CAMERA_* 仅在证据充分时调整，否则记录未查明。
3. 编辑器内用 `build_creation_scene.py --login` 重建 L_Login（或经 MCP uepy 走等价渲染/材质更新），PIE 截图对照参考（1440x900），写可复制验收命令与期望输出；确认没破坏其他 19 组 arch 与登录 UI。
4. 用 UAT 不关编辑器重烤 Shipping（`RunUAT.bat BuildCookRun ... -build -nocompileeditor -cook -stage -pak -archive`，见 NEXT-SESSION §784）+ `py Tools/check_package_freshness.py` 期望 `PACKAGE FRESH` + 真实启动器启动截图对照。
5. 收尾：报告 + NEXT-SESSION 新节 + current.json（`py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`）+ 门禁（preflight/audit_data/audit_tooling/harvest_skill --check）+ 工作提交与指针提交。

## 验收命令与期望

```bash
cd /c/Users/tk/Desktop/lingxujie
py Tools/preflight.py
# 期望：PREFLIGHT: ready
py Tools/check_package_freshness.py
# 期望：PACKAGE FRESH ... ; INTEGRITY: ... (ok) ; exit 0
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
bash Tools/log_scan.sh
# 期望：RESULT: 0
py Tools/harvest_skill.py --check
# 期望：class register is up to date
```

重建与截图对照验收命令见报告；证据图：酒旗无黑框的 PIE/Shipping 截图、地面路缘/浅色石板地截图，与参考 `Docs/reference/login_flow/02_login_dialog.png` 并排对照。

## 覆盖范围与盲区

- 覆盖：alpha 全类审计表（20 组，逐组有/无 alpha 与处理状态）、Masked 材质读回（blend_mode/opacity mask 连接）、PIE/Shipping 截图并排对照；地面/路缘固定源证据与材质/光照修改前后对照。
- 盲区：研究区固定源若无法确认石路缘对象将如实写「未查明」并标 blocked；`check_package_freshness.py` 仅 mtime 判据；Shipping 截图只覆盖登录初始画面。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：报告 `Docs/reports/LXJ-741-login-ground-and-sign.md`；把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（末行 `skill doc : matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`。

## 结果（≤5 行）

- A 已修（verified）：20 组 arch alpha 全审（3 组有截断 alpha：daco00 38.51%、daco01 6.01%、54_nanju_water00 69.14%；17 组全不透明），RGBA 重导 + `M_LZ_103C_ARCH_BakedMasked`（Masked/clip 0.5/BaseTex.A→OpacityMask），3 组 MIC 改指 Masked；PIE 与 Shipping 真启动器截图酒旗无黑框（`LXJ741_packaged_connect_dialog.png`）。
- B 地面偏橙已修（verified，f552e467）：103 本地地面材质 `/Game/Moxiang/M_LZ_103_GroundTile` 改 UNLIT（颜色→Emissive，新客户端侧局部映射，不改固定源/map17 共享 master/全局灯光）；`GROUND_BUILD: PASS`、三场景 check PASS、材质读回 MSM_UNLIT；PIE 地面 (184,174,156)≈参考 (176,154,145)，真 Shipping (153,138,112)（旧 Lit 包 (191,148,100)）。
- B 未修完：前景连续浅灰石路缘/台阶在固定 103 载荷（stm 20 组/103.map 36 对象/hfl 全 0/index 无路缘槽）里不存在、live `Map.pak` 被 `MHClient-Connect` 锁定 → blocked（需 owner 关闭占用或给只读副本）；Shipping 比 PIE 暗 15–25 未查明；酒旗偏 40/30px、门板宽 282 vs 270 未查明。
- Shipping：UAT 重烤（`-NoEditorBuild`）→ `PACKAGE FRESH`，真启动器 PrintWindow 截图复验。
- 收口（owner 2026-12-31 00:43 指令）：前景连续灰石路缘记为「固定源 CN2025 103 无此几何」（不造替身、不跨版本移植）；`Map.pak` 被 `MHClient-Connect` (pid 19040) 独占锁 → blocked（owner 已关闭/将提供只读副本，解阻后再只读验 2026 版 103 是否有版本差异，不再尝试读取）；Shipping vs PIE 色差、整体偏暗饱和、酒旗偏移/门板宽 282 vs 270 拆为独立候选、不在本卡继续。
- 完整证据：`Docs/NEXT-SESSION.md` §790/§791/§792 / `Docs/reports/LXJ-741-ground-sign-2026-12-31-round6.md` / `Docs/reports/LXJ-741-closeout-2026-12-31-round7.md`；门禁见 §791/§792。
