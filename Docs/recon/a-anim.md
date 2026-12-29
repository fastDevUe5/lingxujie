# a-anim — A04 / A05 原客户端 ANM 消费端静态验证

- Timeline: tree=tree-8d367737154e100b; tasks=a-anim
- 范围：只读 DLL 静态分析（Ghidra 12.2 headless + objdump 风格反汇编）；不联网、不运行客户端/官方服、不启动 GUI、不改研究区。
- 机器可读结果：`Docs/recon/a04.json`（A04 verified，10 条证据）、`Docs/recon/a05.json`（A05 verified，7 条证据）。
- 临时脚本与中间输出只在 `Saved/AgentScratch/a-anim/`（build_reports.py、struct_stats.py/out、out\disasm_core.txt 等）。

## DLL 与基址

| DLL | SHA-256 | image_base |
| --- | --- | --- |
| SS3DGeometryForMuk.dll | 见 a04.json `dlls[].sha256` | 0x63000000 |
| SS3DRendererForMuk.dll | 见 a04.json `dlls[].sha256` | Renderer 基址见 a04.json |
| SS3DExecutiveForMuk.dll | 见 a04.json `dlls[].sha256` | 见 a04.json |

所有 VA 均为镜像基址 + RVA；RVA 已与 VA-image_base 自动校验一致。

## A04 — ANM 时间/关键帧采样、边界与 key_step

**状态：verified（采样/比较器直接证据）；部分环节明确 blocked 或 hypothesis_only，见下。**

### 已证事实（Geometry，VA/RVA 见 JSON）

1. **头部装载** `FUN_63013770`（loader）：把 ANM 对象字段写入 `animObj`：`+4=unaff_ESI`、`+8=unaff_EBP`、`+0xc=unaff_EBX`、`+0x10=uStack_ac`、`+0x14=uStack_a8`、`+0x18=uStack_a4`，并把 `*(this+0x18)` 复制到子对象 `+0xa8`。另有 `FUN_63014260` 写 `+8` 等字段。字段语义按 sampler 对数组端点的读取反推：
   - 数组指针偏移：rotation `+0x98`（stride 0x18，帧号在记录 `+4`）、position `+0x9c`（stride 0x14）、scale `+0xa0`（stride 0x24）。这与研究区 `Reports/ghidra-anm-channels.json` 的数组偏移/步长结论一致。
2. **按 key 索引的 BST**：`FUN_63013cc0` 用 `FUN_63006060` 插入树节点（等 key 归左子树：`if (*puVar2 < param_1) right else left`）；采样器统一调用 `FUN_630060d0(tree, outLo=&a, outHi=&b, t)`：
   - 命中精确 key → `*outHi = node[3]`，返回 0；
   - 落在两个 key 之间 → 返回 1，`*outLo=lo record`、`*outHi=hi record`；
   - 超出最大 key → 返回 0xffffffff，`*outHi=max record`。
   该函数只按 key 比较，不关心文件头的 first/ticks/speed。
3. **位置采样** `FUN_63013a80`：`if (count != 0)` 才采样；`firstKey = *(u32*)(array[0]+4)`，`lastKey = *(u32*)(array[count-1]+4)`；时间 `t < 0` 时把 `float` 时间加上常量 `4294967296.0f`（RVA 0x284b8 字节 00 00 80 4f = 4294967296.0f，用于把负差值折算成有符号差）；随后 `t < firstKey → t=firstKey`、`t > lastKey → t=lastKey`（对 u32 端点做无符号比较），在 [firstKey,lastKey] 内用 BST 取 bracket 并线性插值。输出与旋转/缩放同型。
4. **旋转采样** `FUN_630140d0`、**缩放采样** `FUN_63013ba0`：结构与位置相同；旋转用四元数最短路径/插值，缩放走 `SetScaleMatrix`。数组为空 (`count==0`) 时不产生该通道输出（`p_tigerbaby_07` 的 scale 数组 count=0）。
5. **key_step 字段**：`FUN_63013730` 中 `if (*(void**)(animObj+0xa4) != 0 && *(int*)(animObj+0xa8) != 0) uVar1 = FUN_63007150(*(void**)(animObj+0xa4), *(int*)(animObj+0xa8));`；`FUN_63007150` 按索引访问数组并在标志位 `(*(byte*)(arr+8+idx*0x10) & 1)` 置位时调用虚函数/清零。**未定位到该函数写入数值 key_step 的常量 2/3/5，也未定位 header 中 key_step 的数值消费**。结构侧文件（108_birda=2、20_horse_01=3、p001_a_06=5）字段值经结构脚本实测，但客户端数值语义 `hypothesis_only`。
6. **FPS / time→frame 换算**：未在已反编译函数中定位 `fps/tick` 消费；`speed=30` 仅结构值，换算公式 `blocked`（不写成验证）。

### 三种结构样本（静态解析，不运行客户端）

| 文件 | header(first,last,ticks,speed) | key_step | 重采样后 distinct keys | 实测键范围 |
| --- | --- | --- | --- | --- |
| p_tigerbaby_07.anm（哨兵） | first=4294967295, last=74, ticks=160, speed=30 | 1 | pos/rot 75, scale 0 | 0..74 |
| p_tigerbaby_01.anm（first=1） | first=1, last=117, ticks=160, speed=30 | 1 | pos/rot 117 | 1..117 |
| 108_birda.anm（key_step=2） | first=0, last=269, ticks=160, speed=30 | 2 | pos 135 / rot 136 | 0..268 / 0..269 |
| bok.anm（key_step=2, 三通道） | first=0, last=149, speed=30 | 2 | 75/76/75 | 0..148 / 0..149 |
| 20_horse_01.anm（key_step=3） | first=0, last=99, speed=30 | 3 | 34/34 | 0..99 |
| p001_a_06.anm（key_step=5） | 0, 55, speed=30 | 5 | 12/12 | 0..55 |

结构侧只能支撑 header 字段值、记录数、记录内帧号/键范围；它**不能**证明客户端会按 key_step 抽样或按 FPS 换算帧号。

### 证据入口（完整 excerpt 见 a04.json）

- `FUN_63013a80`（pos）：`if (*(int *)((int)this + 8) != 0) { ... }`（+8 是块内 pos key 数，不是 animObj.first）；端点来自 `array[0]+4` / `array[count-1]+4`。
- `FUN_63006060`（BST insert，等 key 归左）。
- `FUN_630060d0`（search：`if (*(int *)(iVar1 + 0x10) == param_4) { *param_2 = iVar1; return 0; }`）。
- `FUN_63013730` / `FUN_63007150`（key_step 可疑入口，无常量 2/3/5 直接证据）。
- `FUN_63016480`（Executive 边界/时间比较器，见 A05）。

## A05 — p_tigerbaby_07.anm：first=0xFFFFFFFF, last=74

**状态：verified（“已定位的消费端中不存在 0xFFFFFFFF 哨兵特判，也不存在无符号回绕/循环”）。**

### 直接证据（SS3DExecutiveForMuk.dll，`FUN_63016480`，VA 0x63016480）

反汇编（`out\disasm_core.txt` 约 276-300 行）：
```
630164be MOV ESI,[ESP+0x214]      ; time (param)
630164c6 MOV EDI,[ESP+0x54]       ; slotDesc
630164ca MOV EAX,[EDI+4]          ; slotDesc+4 cap
630164d1 CMP ESI,EAX
630164d3 JBE 0x630164de           ; unsigned: time <= cap → keep
630164d5 MOV [ESP+0x218],EAX
630164dc MOV ESI,EAX              ; else time = cap
630164de TEST EAX,EAX
630164e0 JZ 0x630164fa
630164e2 MOV ECX,[EDI+8]
630164e5 MOV ECX,[ECX+ESI*4]
630164e8 TEST ECX,ECX
630164ea JZ 0x630164fa
630164ec MOV EDX,[ECX+0xc]        ; animObj + 0xc = last_frame (74)
630164ef MOV EDI,[ESP+0x214]
630164f6 CMP EDI,EDX
630164f8 JC 0x63016503            ; unsigned: time < last → keep
630164fa MOV [ESP+0x214],EDX      ; else time = last (74)
63016501 MOV EDI,EDX
63016503 ...
6301650f MOV [EAX],EDI            ; out[0] = clamped time
63016511 MOV [EAX+4],ESI          ; out[1] = slot
63016514 MOV [EAX+0x14],ECX       ; out[?] = animObj
6301651b CALL 0x63009b20
```
- 两个比较都是**无符号上界钳制**（`CMP/JBE`、`CMP/JC`），不是有符号 `-1` 判断。时间超过 last 被钳到 `last_frame`（74），不超过则保留；没有下界钳制，没有取模/循环（循环需取模或回绕，这里没有）。
- **没有读取 `animObj+8`（即 header first）**：对 `this+8` 的读只出现在 loader 写入/无关结构，`0x63013a80` 里的 `+8` 是块内 pos 数组计数。因此对于 p_tigerbaby_07，`first=0xFFFFFFFF` 在已定位执行路径中是**惰性值**：它不参与比较、不被绕过、不触发特判。
- `FUN_63013a80`/`FUN_630140d0`/`FUN_63013ba0` 边界用**键数组端点**：firstKey = `*(u32*)(array[0]+4)` = 0，lastKey = `*(u32*)(array[count-1]+4)` = 74（结构脚本实测）；越界分别钳到 0 / 74，即 hold first / hold last 行为；与 header 的 first=0xFFFFFFFF 无关。
- 0xFFFFFFFF 出现的其他位置均无关：SEH `local_4` 初值（FUN_630136a0 / 63013f10 / 63014050）、FUN_630144e0 / FUN_630147c0 失败返回值、FUN_63016310 中 slot entry `+200` 的链标记比较。**不把“像 -1”当支持。**
- p_tigerbaby_07 无 scale 记录（count=0），缩放采样器不产生输出；位置/旋转数组 75 个 distinct key，范围 0..74。

### 限制

- 只覆盖已反编译/已扫描的代码路径；未定位的 header first/ticks/speed 消费者、FPS→frame 换算、key_step 数值 2/3/5 语义不能视为已证明（a04 中分别标 blocked/hypothesis_only）。
- `FUN_63016480` 的 `slotDesc+4` cap 来源未继续追溯；只证明了该比较器本身的上界钳制行为。
- 未做运行时观察（B 类禁止）。

## 机器校验

```powershell
cd C:\Users\tk\Desktop\lingxujie\Saved\AgentScratch\a-anim
py validate_out.py
# 期望: a04.json ... A04 verified missing: [] evidence: 10 / a05.json ... A05 verified missing: [] evidence: 7，且每行 va/rva ok
```

## 盲区 / 下一步

1. A04 的 FPS/ticks→frame 换算与 header first/ticks/speed 的真实消费点：需继续在 Executive/Renderer 非 ANM 函数中追踪 `animObj+4/+8/+0x10/+0x14/+0x18` 的读者（候选：slot 更新/驱动循环），目前 `blocked`。
2. key_step 2/3/5 数值语义：`FUN_63007150` 可疑但无常量；需在加载或驱动处找乘法/步进常量，当前 `hypothesis_only`。
3. 0xFFFFFFFF 哨兵若在未反编译模块（Renderer 渲染插值）另有特判，需扩展扫描；当前只对已定位执行路径下结论。
