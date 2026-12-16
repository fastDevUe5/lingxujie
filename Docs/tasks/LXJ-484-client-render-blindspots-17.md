# 任务卡：LXJ-484（固定 CN2025 客户端渲染剩余盲区：D3D 上传 / TGA-DDS / alpha）

> owner：`owner 2026-12-16 “继续追查”`（接 LXJ-482/483 已证实的 TIF 行翻转）。
> 执行级别：`L1 研究/判定`；scope：`map_rebuild`；工程基线：`29b7ce6`（LXJ-483）/ `2123e50`（交接指针）。
> 状态：`done`（2026-12-16；A 部分收口、B/C 方向已证、D 无参考帧）
> 已完成：固定 `SS3DRendererForMuk.dll`（75d65e76…）的 `CTextureManager::AddTexture`（`FUN_64013670`）TIF 分支
> 调用 `FUN_6400ba70`，后者把源行 `r` 写到目标行 `height-1-r`；无 DDS 回退。TIF 行翻转已证；14 个 TIF 槽已统一
> TIF + 1-raw（LXJ-483）。
> 本卡只追剩余四项：**A** TIF 载入后的 D3D 上传是否二次翻转；**B** 其它 91 个 `.tga` 槽的客户端
> DDS/TGA 身份与 V 方向；**C** alpha（`TEX_FLAG_ALPHA_OPASITY`、`TRANSP_TYPE_FILTER`、`DEFAULT_ALPHA_REF_VALUE=200`）
> 的固定渲染语义；**D** 是否有固定客户端参考帧可对照。证据不足就明确写“未查明”，不冒充已验证。

## 唯一目标

把 LXJ-483 报告里列出的 A/B/C/D 四项逐项落到**固定 CN2025 客户端证据**或明确的“未查明”：

- A：反编译/反汇编 `FUN_64011280` → `FUN_64010990`（CreateTexture）/ `CreateTextureWithBitmap`，确认 TIF 行翻转后
  D3D 上传没有第二次 V 翻转；或者明确未查明。
- B：固定 STM 的 91 个 `.tga` 槽走 `AddTexture` TGA 分支（先 `CreateTextureWithDDS`，失败再 TGA）；确认它们在新管线都
  解析到 DDS、且 DDS 加载/上传方向使 raw UV 正确；若发现方向错，按客户端修正（仅在证据充分时）。
- C：定位固定客户端 `MaterialManager`/`PLMeshObject` 或等效 alpha 代码，确认 TIF 的 `TEX_FLAG_ALPHA_OPASITY` +
  `TRANSP_TYPE_FILTER` 到底走 alpha test（200/255）还是 alpha blend/其他；判断新 `M_Map17_Masked` 是否符合客户端。
- D：若固定客户端无法运行/无截图，明确“无参考帧”，并请求 owner 提供 CN2025 同一灯/草截图；不拿旧验收主图冒充。

## 允许修改

- 研究区只读文件、`Saved/scratch` 的 Ghidra 项目/临时脚本。
- 工程：`Docs/MAP-TEXTURE-V-TRUTH-17.md`（补充 A/B/C/D 结果）、相关地图/技能/数据文档、`workflow/current.json`、
  `lessons.json`/`WORKFLOW-CORE.md`、`NEXT-SESSION.md`、任务卡。
- 若 B/C 证明现有资产有错：`Tools/replica_map_materials.py`、`Tools/replica_map_convert.py`、`Tools/replica_map_verify.py`
  和对应材质/UV 资产；但须先有固定客户端证据，并重新验证/回归。
- 禁止：无证据改 UV/材质/贴图；把旧验收当客户端；改角色/其它图/碰撞/灯光（除非回归）；跑 RunGame；关重启编辑器；
  改窗口/相机默认。

## 禁止

- 无证据改 UV/材质/贴图；把旧验收当客户端。
- 改角色/其它图/碰撞/灯光（除非回归）；跑 RunGame；关/重启编辑器；改窗口/相机默认。
- 把 A/B/C/D 的未定位部分（设备创建 vtable 目标、alpha ref、TGA fallback）写成已验证。

## 执行步骤

1. 写卡 + current in_progress + preflight。
2. A：对固定 `SS3DRendererForMuk.dll` 的 `FUN_64010990` 做反编译/反汇编；若 Ghidra 反编译失败，至少确认调用路径、
   D3D 创建函数的入参/行拷贝，以及有没有第二处 `height-1-r` 循环。记录 RVA、函数调用的 API/vtable。
3. B：固定 `AddTexture` TGA 分支（`CreateTextureWithDDS`）；定位固定 DDS 加载/创建；核对 91 个 `.tga` 槽的材质
   plan 全部 DDS、纹理身份/方向；记录是否需改。
4. C：找固定 `MaterialManager`/mesh alpha 状态；如无法静态定位，写清疑点 A/B/C，不强行改 masked。
5. D：检查研究区/工程是否有 CN2025 客户端同机位参考帧；没有就写明需要 owner 提供。
6. 写结论到 `MAP-TEXTURE-V-TRUTH-17.md` §4/§6；门禁；交接节 525。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
# 研究区固定 DLL：
Get-FileHash C:\Users\tk\Desktop\moxiang-study\client\SS3DRendererForMuk.dll -Algorithm SHA256
# 必须 75D65E76…C91FF70
# Ghidra（地址以反编译结果为准）：
#   FUN_64011280 -> FUN_64010990；确认 D3D 上传是否有第二次行翻转；输出存 Saved/scratch/...
# 数据：
py Tools\replica_map_materials.py --verify-inputs
# 91 个 .tga 槽全部 chosen ext=dds；14 个 .tif 槽全部 chosen ext=tif（13 resolved）
py Tools\audit_data.py
# skill doc matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：A/B/C/D 的固定客户端代码/数据证据；必要时修正明确错误。
- 不覆盖：运行固定客户端/联网/安装；无参考帧时不主观判断；不扩展其它图/角色。
- 可能结果：`FUN_64010990` 反编译失败 → A 未查明；alpha 代码不可定位 → C 未查明；参考帧不存在 → D 未查明。
  未查明必须如实写，不用旧验收替代。

## 止损

同一函数/路径两次无新证据就停，写清函数/RVA/已查范围/怀疑原因/下一步建议；不连续改参数试。

## 交接

- 写 `NEXT-SESSION` 第 525 节；`py Tools\handoff.py --spec Saved/scratch/handoff.json`；门禁同上。

## 结果（≤5 行）

- A：`FUN_64011280`/`FUN_64010990`/`FUN_64010c00`/`FUN_64010fc0` 内未发现第二处行翻转；`FUN_64010990` 的
  vtable `+0x50` 设备创建目标仍未定位/反编译，故“绝对无二次翻转”仍留尾。
- B：固定 TGA 分支先调用 DDS loader `FUN_64010fc0`（`.dds`/DDS magic/0x7c 头，直接复制 DDS 行，无 V 翻转）；
  当前 91 个 `.tga` 槽全部 chosen ext=`dds`，raw UV 与固定 DDS 一致；TGA fallback 当前无槽触发。
- C：TIF alpha flag `0x10000000` 在固定代码走 `FUN_6400ac40` 的 **alpha test + alpha blend**（`ALPHATESTENABLE=1`）；
  新 `M_Map17_Masked` 的 alpha test 方向一致，客户端额外 blend 未复刻；固定 alpha ref 200 设置路径未定位。
  旧参考源码“该 flag 关 alpha test”与固定 DLL 不一致，以固定 DLL 为准。D：研究区/工程无 CN2025 参考帧，需 owner 提供。
- 本轮未改贴图/材质/UV 资产；证据追加到 `Docs/MAP-TEXTURE-V-TRUTH-17.md` §6，L052 记录；门禁见交接 525。
