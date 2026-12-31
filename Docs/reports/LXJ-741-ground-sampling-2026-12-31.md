# LXJ-741 地面采样底层依据（2025 客户端二进制逆向 + 参考源码对照，2026-12-31）

> 原资产修改：否（本文只读核查；未改任何原版资产/新客户端资产）

> **更正（2026-12-31 10:40，后续复核）**：下方“我方现状与缺口 / 下一步”中“缺奇偶 -1 平移、MIRROR 采样、dir 旋转未对应”的结论不成立。原式 `u=x/200-parity_x-rect.x/200`、`v=z/200-parity_z-rect.z/200`，再乘 `R(dir)` 并经 MIRROR 三角波后，当 `rect.x/rect.z` 为 400 的整数倍时，数学上恒等于当前材质的“格内 `frac` + swap/flip”。`103.hfl` rect=`0/0/51200/51200`、65536 格 direction 全 0，所以当前 `Tools/replica_map_materials.py:1237` 的格内局部 UV 已是原版结果；把奇偶 `-1`/镜像放在全局坐标才会造成历史上的每格乱拼（见 `Docs/sessions/NEXT-SESSION-117-166.md` 第 137 节、`Docs/UE5-Gotchas.md` #130）。回归审计 `py Tools/audit_ground_sampling.py` 实测 26825 个 103 采样与四方向全网格最大误差 `< 1e-16`。本次**未改材质/资产**；当前画面与 2026 参考地面内容不同属于固定源 2025 atlas（粉红 cobble）与 2026 参考（浅灰石板）的版本/资源差异，2026 `Map.pak` 仍 blocked，不能据此归因为采样公式。

## 结论（原版事实，measured = Ghidra 反编译 + 字节常量实测）

原版地面不是「把整张 tile 贴图拉伸铺满一个 200×200 格」这么简单。原版在
`SS3DRendererForMuk.dll`（348160 B，sha256 `75d65e76f5a21b0c06e3bcb485927e5c88c8cd75d5c64fbf1ef78b43ec91ff70`）
里的 HField 渲染路径是：

- `CHFieldObject::Render(0x64008710, 1748 B)`（vtable `0x6403f6bc` slot 55）逐 tile buffer 调用：
  - `FUN_64007930(manager, tileIndex, 0)` = `SetIndexedTexture`；
  - `FUN_6400af00(4×matrix, rect, tileSize, 0, dir)` = `SetHFieldTexMatrix4`；
  - sampler 设为 **MIRROR**（U/V），`D3DTSS_TEXTURETRANSFORMFLAGS=2`，TEXCOORDINDEX=CAMERASPACEPOSITION，
    uv 走 D3DTS_TEXTURE0 矩阵（先乘 `renderer+0x290` 的 inverse view）。
- `SetHFieldTexMatrix4(0x6400af00, 406 B)` 的实际算法（`_DAT_6403f53c=1.0f`，`_DAT_6403f808=-1.0f` 实测字节 `0000803f` / `000080bf`）：

```
f = 1.0f / tileSize;                 // tileSize = *(manager+0x7c) = HFL fTileSize (=200)
base M: M[0]=f (_11), M[9]=f (_32), M[15]=1.0f;  // u = x/tileSize, v = z/tileSize
tx = f * rect[0] * (-1.0f); ty = f * rect[2] * (-1.0f);   // rect = 对象 rect 12 floats，取 x、z
四份矩阵：
  M0: M[12]=tx,     M[13]=ty                      // 偶/偶
  M1: M[12]=tx-1.0f,M[13]=ty                      // x 奇
  M2: M[12]=tx,     M[13]=ty-1.0f                 // z 奇
  M3: M[12]=tx-1.0f,M[13]=ty-1.0f                 // 双奇
再对每份 M 做 M = M × R(dir)，R(dir) 为 0/1 旋转翻转矩阵（1.0f 项）：
  dir0: R11,R22,R33,R44 = 1
  dir1: R12,R21,R33,R42,R44 = 1
  dir2: R11,R22,R41,R42,R44 = 1
  dir3: R12,R21,R33,R41,R44 = 1（R42=0）
```

- 结论：**原版一个 tile 的整张 64×64 贴图映射到 200×200 世界单位（≈3.125 单位/texel）**，
  按 tile 索引 (x,z) 的奇偶对 u/v 各减 1，再按 tile buffer 的 direction 做 90° 旋转/翻转，
  sampler 用 MIRROR 采样；完全不是「每 texel=1 单位、无限重复」的采样。
  另外 `SetHFieldTexMatrix(0x6400ae90, 98 B)` 是 alpha map 用的整对象包围盒映射（与 tile 无关）。
- 与反编译源码 `C:\Users\tk\Desktop\moxiang-study\...\4DYUCHIGX_RENDER\HFieldObject.cpp:173-381`
  的调用序列一一对应（SetIndexedTexture → SetHFieldTexMatrix4 → COLOROP MODULATE → MIRROR →
  CAMERASPACEPOSITION → 逐 indexEntry 设置 texture matrix → DrawIndexedPrimitives）。

## 我方现状与缺口（导入器推断）

- `Tools/replica_map_materials.py:1237 make_ground_material` 现在：
  世界 XY → uv = XY / extent(51200)，采样 index 贴图得 slot/dir，
  `cell_frac = frac(uv*256)`，用 dir 做 swap/flip（`Fmod(dir,2)` / `floor(dir/2)`），
  在 8×8 atlas 中取 slot 格并做 inset 采样，乘 Macro 与 VCH Shade 贴图。
- 缺口：**没有原版的奇偶 `-1.0` MIRROR 平移**（且我们的 tile 是 256 格 index 图，每格 200 单位、整格拉伸整张 tile，
  这点与 1/200、1 text repeat per tile 的尺度一致，但奇偶镜像缺失会破坏原版 MIRROR 造成的镜像平铺连续性）；
  atlas 是 8×8 合并并 inset，采样器不是 MIRROR；需要核对 dir 旋转矩阵方向与翻转是否与原版 R(dir) 一致。
- 下一步（未做）：按上式在 UE 材质消费端重建采样（世界坐标 → (x-rect.x)/200 等；奇偶镜像；dir 旋转；
  MIRROR 采样）。**不动原版资产**；纹理 atlas 与 index/macro/shade 仍在导入器侧确定。

## 复现命令与证据

- Ghidra 工程：`C:\Tools\ghidra_projects_render\RENDER.gpr`（SS3DRendererForMuk.dll 已导入，1196 函数全部成功反编译）。
- 全量反编译：`Saved/AgentScratch/lxj980_render_all2.c`（1196 个 FUNC）。
- 关键函数：`Saved/AgentScratch/l982_FUN_64008710.c`（Render）、`Saved/AgentScratch/l983_FUN_6400af00.c`（SetHFieldTexMatrix4）、
  `Saved/AgentScratch/l983_FUN_6400ae90.c`（SetHFieldTexMatrix）、`Saved/AgentScratch/l983_FUN_6400ac40.c`（BeginAlphaMeshObject）、
  `Saved/AgentScratch/l983_FUN_64007930.c`（SetIndexedTexture）。
- 常量字节核对：`Saved/AgentScratch/l984_consts.py` → 0x3f53c=1.0、0x3f808=-1.0。

## 盲区

- `_MatrixMultiply2_12` 的乘法方向按 D3D 约定推出（M × R，行向量）；后续仍需以 PIE/打包截图做一次视觉确认。
- VCH 顶点色（stage0 MODULATE）与动态光/alpha 的完整混合链路尚未逐条核对。
- 花瓣透明（flower00.TGA `dwFlag & TRANSP_TYPE_FILTER`）原版真实混合公式仍未查明（前报告已列）。
