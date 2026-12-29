# A02 / A03 — MOD 蒙皮权重与 plane 分支静态逆向

范围：`A02`（BLK-002 `costume_wing_15.mod` 零权重顶点如何处理）与 `A03`（MOD plane 分支 `(mesh_flag & 0xF)==3` 的解析布局/校验）。
方法：静态文件分析 + 无窗口 Ghidra 12.2 headless 反编译；未联网、未运行原客户端/官方服、未启动可见 GUI、未改研究区文件。
产物：`Docs/recon/a02.json`、`Docs/recon/a03.json`、本文件。临时分析物在 `Saved/AgentScratch/a-modskin/`。

## 0. 被分析的 DLL

| 模块 | SHA-256 | Ghidra image base |
| --- | --- | --- |
| `moxiang-study\client\SS3DGeometryForMuk.dll` | `8D97819B1A5380EE40C534E9EA4C859576DBEE65F82943A249B5E6A78A10579F` | `0x63000000` |
| `moxiang-study\client\SS3DGFunc.dll` | `2DA3028A88B60A2328FE682BFE4FFC4A67EAB6489D35E4A5080E1587C0F1540A` | `0x68000000` |
| `moxiang-study\client\SS3DRendererForMuk.dll`（上下文，未进入证明链） | `75D65E76F5A21B0C06E3BCB485927E5C88C8CD75D5C64FBF1EF78B43EC91FF70` | `0x64000000` |
| `moxiang-study\client\SS3DExecutiveForMuk.dll`（上下文，未进入证明链） | `520B3752E744199E2C206C144A364B49547F6AA52D2D7960104EA0C5AAE22439` | `0x65000000` |

`SS3DGFuncN.dll` / `SS3DGFuncSSE.dll` 也含 `PhysiqueTransform` 字符串，但本报告只引用 `SS3DGFunc.dll` 的反编译体。

## 1. A02 — 权重读取 / 归一化 / 蒙皮消费者

**状态：`verified`（静态代码层面）**。运行时画面未观察。

### 1.1 结论

权重是 MOD 里原始的 IEEE-754 float，**没有归一化、没有 clamp、没有求和校验、没有除零、没有零权重跳过、没有错误分支**。蒙皮消费端无条件按 count 循环，逐骨累加 `weight * (M[bone] * localPos)`。

对 BLK-002 的 `costume_wing_15.mod` 顶点 1313 / 2582（`bone_count=2`、`weights=[0.0,0.0]`、`p_bone=[22,15]`，分别被面引用 2 次 / 1 次）：

- 循环正常执行 2 次，每项乘 `0.0`，`outPos = (0,0,0)`（模型空间）；
- 不是 skip，不是 clamp，不是除零，不是报错——属 **其它：静默塌缩到模型空间原点**；
- 渲染器的模型矩阵预计把它落到物体 pivot，但这一步未在 Renderer 里追（列为 `hypothesis_only`）；
- **0.001 权重和容差未改**；该发现不支持放宽容差，它是数据本身的退化结果。

### 1.2 证据（DLL / VA / 字段 / 指令）

- **消费端** `SS3DGFunc.dll` `_PhysiqueTransformPosAndWriteUV_24` **VA 0x680044b0（RVA 0x44b0）**：
  - strip 表项 5 字节：`u8 count @0`、`int32 recordPtr @+1`（`uVar6=(uint)*param_2; piVar5=*(int**)(param_2+1)`）。
  - 记录 0x2c 字节（`piVar5 += 0xb`）：`dword0 = boneIndex`（`*piVar5 * 0x40 + 矩阵基址`）、`float weight @+4`（`fVar1 = (float)piVar5[1]`）、`float x,y,z @+8/+0xc/+0x10`（`piVar5[2..4]`）。
  - 累加式：`fVar8 += (x*m00+y*m10+z*m20+m30) * weight`，y、z 同理；**循环体内没有对 weight 的任何比较/修正/除法**。
  - 变体 `_PhysiqueTransform_20` **VA 0x68004420（RVA 0x4420）** 为同一循环（仅位置）。
- **Geometry 转发** `FUN_630028a0` **VA 0x630028a0**：`_PhysiqueTransformPosAndWriteUV_24(param_1, *(this+0xc), param_2, *(this+0), param_3, param_4)`，证明 mesh 路径用的是这个消费者。
- **结构分配** `FUN_63005cd0` **VA 0x63005cd0**：`this+0 = nStrips`、`this+4 = nRecords`、`this+0xc = operator_new(nStrips*5)`、`this+0x10 = operator_new(nRecords*0x2c)`。
- **反序列化（两个版本分支）**：
  - `FUN_63005e50` **VA 0x63005e50**：读 12 字节头 → 读 `unaff_ESI*5` 字节 strip 表 → 读 `<<5`（×0x20）记录字节到临时区 → 每条拷 8 dword 进 0x2c 记录；**不改 weight**。
  - `FUN_63005dd0` **VA 0x63005dd0**：读 12 字节头 → 读 `0x3c` 字节 strip 表 → 读 `n*0x2c` 记录；**不改 weight**。
- **绑定** `FUN_63005f70` **VA 0x63005f70**：只改写 `record+0`（骨 id→骨对象→骨索引 +8）和 strip 表的 int32 字段（记录索引→记录指针，步长 5）；**从不读写 `record+4`（weight）**。
- **序列化对照** `FUN_63005d30` **VA 0x63005d30**：写 12 字节头、每条 5 字节 `{u8 count; int32 (ptr-base)/0x2c}`、`nRecords*0x2c` 原始记录 → weight 原样落盘。
- **加载入口** `FUN_63003470` **VA 0x63003470**：解析 mesh 头/数组后按版本（Ghidra 显示为 `puStack_8 < 2`）选 `FUN_63005e50` 或 `FUN_63005dd0`，再按 `this+0x18c` 的低半字节走 plane 分支。目标 mesh `mesh_flag=16`，**不走** plane 分支。

### 1.3 对 BLK-002 的静态推演

```
count = *strip = 2
k=0: w=0.0, bone=22 -> out += (M22 * local0) * 0.0 = (0,0,0)
k=1: w=0.0, bone=15 -> out += (M15 * local1) * 0.0 = (0,0,0)
out = (0,0,0)   // 无分支、无异常
```

### 1.4 盲区 / 限制

1. 仅静态；未运行客户端，未做运行时样例。
2. 两个反序列化变体（`FUN_63005e50` `<2` / `FUN_63005dd0` `>=2`）的版本判定因子被 Ghidra 显示成复用的栈变量（`puStack_8`），**哪一版对应现行 MOD 未坐实**；但两者都不校验/归一化权重，结论不受影响。
3. 实际进程加载 `SS3DGFunc.dll` / `N` / `SSE` 哪一只未运行时验证；反编译体来自 `SS3DGFunc.dll`。
4. Geometry 的 PE 导入表槽位解析脚本（`imp2.py`）因段映射返回 None 失败；符号取自 Ghidra 反编译里已解析的 `_PhysiqueTransformPosAndWriteUV_24`，非原始 IAT。
5. Renderer dump 中没有 `PhysiqueTransform` 引用；(0,0,0) → 物体 pivot 的最终模型矩阵变换未追，故“pivot 定位”仅 `hypothesis_only`；已验证的是蒙皮输出位置本身。
6. 仅覆盖 `costume_wing_15.mod` 的顶点 1313 / 2582。

### 1.5 建议下一步

若需要“画面上落在哪里”的端到端结论：追 Renderer 对输出位置缓冲的消费（模型矩阵乘法），或申请授权的运行时观察把 `costume_wing_15.mod` 当 hold-out。否则按“盘上合法、蒙皮塌缩到模型空间原点”处理，保持 0.001 容差不变。

## 2. A03 — MOD plane 分支 `(mesh_flag & 0xF)==3`

**状态：`verified`（分支定位 + 解析布局 + 无校验，直接静态证据）**；字段物理语义仅 `hypothesis_only`；语料 0 样本，未伪造。

### 2.1 触发与解析

- **`FUN_63003470` VA 0x63003470** 内：
  - `bVar2 = (byte)*(undefined4 *)((int)this + 0x18c);`
  - `if ((bVar2 & 0xf) == 3)`：`operator_new(0x18)` → `FUN_63005cb0` 清零 6 dword → 存到 `mesh+0x1bc` → `FUN_63004060(struct, stream)`。
  - `else if ((bVar2 & 0xf0) == 0x30)`：早退，不读额外块。
  - 其它低半字节：普通路径 `operator_new(this+0x174 * 0xc)` 存到 `mesh+0x1ac` 并流读同样字节数。
- **`FUN_63005cb0` VA 0x63005cb0**：24 字节控制结构构造，6 个 dword 全 0。
- **`FUN_63004060` VA 0x63004060**：
  1. 流读 12 字节到 `struct`（`+0` 为 count）；
  2. `operator_new(*(int*)struct * 100)` 存 `struct+0xc`；
  3. 流读 `count * 100` 原始字节；
  4. 逐条把 `rec+0x5c` 写成 0。
  - **无 count 上限/负数/溢出校验，无 magic/version 校验，无记录级校验**；只有 `operator_new` 返回空时存 null 指针的分支（之后仍以 null 调 `FUN_63004060`，静态看会崩）。
- **序列化对照 `FUN_630040d0` VA 0x630040d0**：`_fwrite(this,0xc,1)` + `_fwrite(records,100,count)` → 盘上布局 = **12 字节头 + count × 100 字节记录**，总长 `0xc + count*0x64`，与读取完全一致。
- **`FUN_63004110` VA 0x63004110**（访问器）：导出 6 dword `{records, count, +4, +8, tag=2, +0x10}`，说明这是带 tag=2 的接口对象。

### 2.2 布局（结构级已验证）

**控制结构（24 字节，`mesh+0x1bc`）**

| 偏移 | 内容 | 依据 |
| --- | --- | --- |
| +0x00 | int32 count（头第 1 个 dword） | `FUN_63004060` 用作 `operator_new(count*100)` 与循环上限；序列化按它写 |
| +0x04 | int32 保留（头 dword 2） | 只被访问器 `FUN_63004110` 导出；语义 hypothesis_only |
| +0x08 | int32 保留（头 dword 3） | 同上 |
| +0x0c | 记录数组指针 | `operator_new(count*100)` 写入 |
| +0x10 | int32 保留 / 上下文 dword | 访问器 param_1[5]；语义 hypothesis_only |
| +0x14 | 未使用（保持 0） | 读/写均无引用 |

**文件内 payload**：`int32 count; int32 unkA; int32 unkB;` 然后 `count × 100` 字节记录，无魔法/版本/边界字段。

**记录（100 字节）字段（偏移来自消费者反编译；物理含义 hypothesis_only）**

| 偏移 | 观测到的访问 | 推断（仅假设） |
| --- | --- | --- |
| +0x0c / +0x18 / +0x30 | 向量读写 | 平面/边界基向量 |
| +0x44 | 传给 `_ComparePlane_8` 的一组 float | 平面方程 |
| +0x58 | int32 子记录数 | subcount |
| +0x5c | 装载后强制清零的指针；析构/深拷贝按非空释放/复制 | 子记录数组指针（延迟填充） |
| +0x60 | 类除数/系数 | 未定 |
| 子记录步长 | 0x24 | 子元素；`FUN_63004200` 在 `param_2==1` 模式读 sub+0x14/+0x18/+0x1c/+0x20（颜色/参数类） |

### 2.3 消费者

- `FUN_6300ab10` **VA 0x6300ab10**：`if (this+0x1bc != null) { FUN_63004140(planeStruct, param_2, 0); FUN_63002700(this,param_2); }` — 每帧更新钩子。
- `FUN_6300ab90` **VA 0x6300ab90**：`if (this+0x1bc != null) { FUN_63004200(planeStruct, param_3..param_6); FUN_63002730(...); }` — 渲染/查询钩子。
- `FUN_630037d0` **VA 0x630037d0**：析构取 `this+0x1bc` → `FUN_630048f0(struct)` 释放记录与 `rec+0x5c` 子数组 → 指针清零。
- `FUN_63004750`：深拷贝（拷贝 100 字节记录；`rec+0x5c` 非空时拷贝子数组）。
- `FUN_630049b0`：在子记录上建 n×n 子网格。

### 2.4 盲区 / 限制

1. **语料 0 / 5,107**：无任何真实文件走该分支；布局由代码 + 序列化器互证，**未做样本往返解析，也未伪造样本**。
2. 100 字节记录与头部的字段物理含义来自 `FUN_63004140` / `63004200` / `63004750` / `630049b0` 的访问模式，属 `hypothesis_only`；硬证据只有偏移/尺寸/读写顺序与 `+0x5c` 清零。
3. **`rec+0x5c` 及子数组的填充者未定位**：`FUN_63004060` 将其清零，`FUN_63004750` 仅在非空时复制，`FUN_630049b0` 建立 n×n 网格；运行期是否/由谁填充是开放缺口。
4. 流 vtable `+0x4c` 是通用读取；该 plane 块在文件中的绝对字节偏移由外层 `FUN_63003470` 决定，因无样本未对应到具体文件偏移。
5. Renderer dump 无 `0x1bc` / `FUN_63004060` 引用；Executive 的 9 处 `0x1bc` 未归因到该 Geometry 对象，未作为证据。
6. Ghidra 对部分寄存器传参显示为伪影（如 `FUN_63005dd0` 的 `(int)piVar4 * 0x2c`、`FUN_63003470` 的 `puStack_8` 版本比较），摘录按原文保留，未静默改写。

### 2.5 建议下一步

把 `(mesh_flag & 0xF)==3` 列为当前切片范围外：无样本不合成。若以后出现样本，做离线往返（`FUN_63004060` 读、`FUN_630040d0` 写）并定位 `rec+0x5c` 的写入者，收口剩余 hypothesis_only 字段。

## 3. 复现路径

- 反编译工具：`C:\Tools\ghidra_12.2\ghidra_12.2_PUBLIC` headless（`analyzeHeadless`），脚本为研究区 `moxiang-study\Tools\ghidra\DecompileFunctions.java`（只读引用）及本代理放在 `Saved/AgentScratch/a-modskin/` 的 `DumpAllDecomp.java` / `getfunc.py` / `scan.py`。
- 全量反编译转储：`Saved/AgentScratch/a-modskin/geom_all.txt`（Geometry）、`gfunc_all.txt`（GFunc）、`rend_all.txt`（Renderer）、`exec_all.txt`（Executive）。
- 取值示例：`python getfunc.py geom_all.txt va 63004060`、`python getfunc.py gfunc_all.txt va 680044b0`。
- 未修改 UE 源码/资产，未提交 git，未写 `Docs/reports` / `current` / `NEXT`。
