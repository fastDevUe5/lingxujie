# 任务卡：LXJ-485（固定 CN2025 渲染链三项收尾：D3D8 CreateTexture / alpha ref 200 / 参考帧）

> owner：`owner 2026-12-16 “继续追那三项”`（接 LXJ-484，固定 CN2025 渲染链剩余盲区）。
> 状态：`done`（2026-12-16；三项证据收尾，本卡不改贴图/材质/UV/关卡资产）
> 执行级别：`L1 研究/判定`；scope：`map_rebuild`；基线：`74374b1`（LXJ-484 工作）/ `61e3031`（交接指针）。
> 固定真源：`C:\Users\tk\Desktop\moxiang-study\client\SS3DRendererForMuk.dll`（SHA-256 `75d65e76…c91ff70`）。

## 唯一目标

把 LXJ-484 留下的三项落到**固定 CN2025 客户端证据**或明确“未查明/需 owner”：

1. `FUN_64010990` 的 vtable `+0x50` 目标是什么（是内部设备创建还是 D3D8 接口），TIF 后有没有第二次行翻转；
2. `ALPHAREF=200` / `ALPHAFUNC` 的固定设置路径在哪，alpha blend 是否/怎样复刻到 `M_Map17_Masked`；
3. CN2025 参考帧与 `test4.TIF` 的现状确认（没有就明确需要 owner 提供）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 525 节、`Docs/tasks/LXJ-484-client-render-blindspots-17.md`
- `Docs/MAP-TEXTURE-V-TRUTH-17.md` §4/§6
- `Docs/SKILL-MAP-RECON.md` 的“UV V 朝向 / TIF alpha”段

## 允许修改

- `Docs/MAP-TEXTURE-V-TRUTH-17.md`（追加 §7、更新 §4 剩余盲区）
- `Docs/SKILL-MAP-RECON.md`（同步 TIF alpha 段）
- `Tools/replica_map_materials.py` **仅注释行**（记录已定位的客户端 alpha 语义；不改判定逻辑、常量、plan 或资产）
- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`、本任务卡、`lessons.json`/`Docs/WORKFLOW-CORE.md`（仅新教训时）
- `Saved/scratch` 的临时脚本与 Ghidra/capstone 输出

## 禁止

- 不改贴图/材质/UV/关卡资产。3 个 TIF 槽（46/103/104）的 masked 分类与 alpha blend 复刻属于可见的资产改动，待 owner 拍板另开卡。
- 不运行安装程序、不让固定客户端联网、不运行固定客户端；不跑 `Tools/RunGame.ps1`；不关/重启编辑器；不改窗口/相机默认。
- 不把未定位的部分写成已验证；不用旧验收主图冒充 CN2025 参考帧。
- 不扩大范围；同一路径两轮没有新证据就停。

## 执行步骤

1. 用 Ghidra/capstone 核对 `FUN_64010990` 的调用点（7 个参数 + `CreateTexture` 字符串）、DLL 的 `d3d8.dll` 导入、以及 `IDirect3DDevice8` vtable 布局（`0x50`=CreateTexture、`0xC8`=SetRenderState、`0xFC`=SetTextureStageState 等）；确认上传路径 `FUN_64010c00` / `FUN_64010fc0` 的逐行复制方向。
2. 追 alpha：`FUN_64013670` TIF 分支 flag `0x10000000` → 材质 builder `FUN_64011f80`（纹理 handle `[2]`/container `+0x28`）→ render path `0x64009fa8` → `FUN_6400ac40`；找 `ALPHAREF`/`ALPHAFUNC`：构造 `FUN_6400fe00` 的 `+0x9f74=0xC8`、setter `FUN_6400c530`（vtable `+0x140`）、init/reset 调用者 `FUN_6400d3a0`（`0x6400e0c7`/`0x6400f188`）。对照 UE `M_Map17_Masked` 的 `Masked` + `OpacityMaskClipValue=200/255`，并核对 13 个 TIF 槽的 masked/base 现状与 alpha 像素统计。
3. 复搜研究区/工程的 CN2025 参考帧；确认 `image-census-records.jsonl` 无 `test4` 记录、slot 96 仍 `MI_unresolved`。
4. 写 `MAP-TEXTURE-V-TRUTH-17.md` §7 与 SKILL 同步，跑门禁，写 `NEXT-SESSION` 第 526 节并 handoff。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
Get-FileHash C:\Users\tk\Desktop\moxiang-study\client\SS3DRendererForMuk.dll -Algorithm SHA256
# 75D65E76...C91FF70
py Tools\replica_map_materials.py --verify-inputs
# MATERIALS: 105 / RESOLVED: 104 / MISSING: 1 (slot 96 test4.TIF) / INPUTS: PASS
py Tools\audit_data.py
# 最后一行 skill doc : matches FIXED_PAYLOAD_17
py Tools\harvest_skill.py --check
# class register is up to date
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh
# RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh
# RESULT: clean
```

固定二进制复核（本地 Ghidra 项目 `Saved/scratch/ghidra_renderer2/Renderer2`；期望见 §7 的地址/指令）：
`analyzeHeadless.bat <project> Renderer2 -process SS3DRendererForMuk.dll -noanalysis -scriptPath Saved\scratch\ghidra -postScript DecompileFunctions.java 64010990 6400c530 6400d3a0 64011f80`。

## 覆盖范围与盲区

- 覆盖：`SS3DRendererForMuk.dll` 的静态调用/状态地址；固定 STM 材质/纹理 flag；当前 materials plan 的 TIF 槽；仓内/研究区的参考帧与 `test4` 载荷。
- 盲区：不运行固定客户端；不反编译系统 `d3d8.dll`（CreateTexture 按 COM/API 契约只分配，不收行数据）；未分析 0x6401a356 这条非 STM alpha 路径是否会跨帧遗留 127/7 状态；没有 CN2025 像素参考帧，blend 的最终观感未验证。
- 本轮不改资产，因此不产生新的关卡重建/截图；素材验证保持 LXJ-484 状态。

## 止损

同一函数/路径两次没有新证据就停止，写清函数/RVA/已查范围/怀疑原因/下一步；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：正文写入 `Docs/NEXT-SESSION.md` 新节（先写文件），再
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 NEXT-SESSION + `current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交见 NEXT-SESSION 第 526 节（handoff `work_commit`）；验收：PREFLIGHT ready / audit_data matches FIXED_PAYLOAD_17 / harvest class register up to date / log_scan RESULT 0 / audit_tooling clean / replica_map_materials --verify-inputs PASS。
- 偏差与风险：未改资产；46/103/104 三个 TIF 槽仍 base（客户端会 alpha-test+blend），alpha blend 未复刻，待 owner 拍板另开卡；无 CN2025 参考帧。
- 完整证据：`Docs/MAP-TEXTURE-V-TRUTH-17.md` §7 / NEXT-SESSION 第 526 节。
