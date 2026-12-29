# A10 / A12 静态逆向结果（a-chx-audio）

日期：2026-12-30
方法：无窗口 Ghidra 12.2 headless（截图/客户端/网络/反作弊/运行时全部未用）
输入：`moxiang-study\client\`（只读）、`moxiang-study\Reports\audio-*.json`、`module-surface.json`、`Docs\reports\LXJ-694-original-client-replica-route.md`
产物：`Docs/recon/a10.json`、`Docs/recon/a12.json`、本文件
临时脚本与反编译输出：`Saved/AgentScratch/a-chx-audio/`（不入库）

## DLL 指纹

| DLL | SHA-256 | Image base |
| --- | --- | --- |
| SS3DExecutiveForMuk.dll | `520b3752e744199e2c206c144a364b49547f6aa52d2d7960104ea0c5aae22439` | 0x65000000 |
| SS3DGeometryForMuk.dll | `8d97819b1a5380ee40c534e9ea4c859576dbee65f82943a249b5e6a78a10579f` | 0x63000000 |
| SS3DRendererForMuk.dll | `75d65e76f5a21b0c06e3bcb485927e5c88c8cd75d5c64fbf1ef78b43ec91ff70` | 0x64000000 |
| SoundLib.dll | `067770704c83d27fe71a555b365da4c38989887db04a131deb78cc4002009555` | 0x10000000 |
| SS3DAudio_muk.dll | `e8bb93f99a4f4c1adf8c918c2ec41777caa6a4944f93a93ab4d582fd853cf927` | 0x66000000 |
| Sound/Miles/mss32.dll | `7855b8fbae917cb8449f2d4361ab61b5ecec4df0a11130d797cb0aa99b4260ea` | 0x21100000 |

音频模块文件名来自研究区清单（`module-surface.json` 的 `all_pe_token_hits`：`SoundLib.dll`、`Sound/Miles/mss32.dll`、`SS3DAudio_muk.dll`）。

## A10 — CHX/CHR 模型/材质/动作槽读取与装配

状态：**verified**（Executive 列表层与槽装配路径有直接反编译证据；下游虚函数的实现不在本轮范围）

### 扩展名分派（SS3DExecutiveForMuk.dll，`FUN_6500aa00` @ 0x6500aa00）

- 扩展名字符串表在 .rdata 0x6501a6a4 起：`CHX`(0x6501a6a4)、`chx`(0x6501a6ac)、`CHR`(0x6501a6b4)、`chr`(0x6501a6bc)、`MOD`(0x6501a6c4)、`mod`(0x6501a6cc)。
- `MOD`/`mod`：单模型分支 —— 经 `*(this+0x10)` 的 vtable +0x10 加载，再调新对象 +0x30 与 +0x18（取 id），返回 `{object, id}`。
- `CHR`/`chr`：打开文件（全局 `[0x65022d30]+0x44`），按 token（+0x48）扫描；遇到每个 `*MOD_FILE_NAME` 调一次 `FUN_65007e80`。
- `CHX`/`chx`：先读头 token（`&0x6501a54c`）再读计数 token（`&0x6501a57c`），然后按该数量迭代 `*MOD_FILE_NAME` 块，逐块调 `FUN_65007e80`。

### 单模型块解析（`FUN_65007e80` @ 0x65007e80）

1. 读 `*MOD_FILE_NAME` 后的文件名 token；loader vtable `[this+0x10]+0x10` 创建/加载模型对象；`[obj+0x18]` 取对象 id（-1 则释放并失败）。
2. 遇到 `*MOTION_NUM`：读计数 token（类型 `0x6501a548`），调 `[obj+0x28](obj, count, id)`，随后读 count 个名字 token，逐个调 `[obj+0x34](obj, name, id, 0)`。
3. 遇到 `*MATERIAL_NUM`：读计数 token，调 `[obj+0x2c](obj, count, id)`，随后读 count 个名字 token，逐个调 `[obj+0x38](obj, name, id, 0)`。
4. 遇到下一个 `*MOD_FILE_NAME`：`unaff_EBP = 2; break;`，返回 2 表示进入下一块；正常结束返回 1；输出 `*param_1 = obj, param_1[1] = id`。

结论：**动作/材质槽按文件内 token 出现顺序追加**（不是先全部动作再全部材质），数量由各自 `*MOTION_NUM`/`*MATERIAL_NUM` 声明；同名再出现时的去重/覆盖不在本函数，取决于 +0x34/+0x38 的实现。

### 第二解析路径（`FUN_650080d0` @ 0x650080d0）

先 `loader vtable +0xfc(name)` 校验，再对 `*MOTION_NUM` 调 `+0x100(name)`、对 `*MATERIAL_NUM` 调 `+0x104(name)`，遇 `*MOD_FILE_NAME` 返回 2。不创建对象，推测为预加载/登记路径（role 为推断）。

### 槽表与选槽/覆盖（`FUN_6500f390` @ 0x6500f390）

- 槽数量 `this+0x7c`；槽数组 `this+0x3c`，步长 8 字节：`+0x00 object*`，`+0x04 model-id/槽载荷`；第 i 槽 = `this + 0x3c + i*8`。
- 顺序：
  1. `param_1 < [this+0x7c]` 否则返回 0；
  2. 扩展名只接受 `chx`/`CHX`（0x6501a6ac / 0x6501a6a4），否则返回 0；
  3. `FUN_6500aa00(*(this+0x20), &rec, 1, filename)` 载入复合记录；
  4. 新对象 `+0x6c`；
  5. 旧槽对象依次调 `+0xa4`、`+0xa8`、`+0x1c`、`+8`（拆除/释放）；
  6. 覆盖 `slot[i]+0x3c = 新对象`、`slot[i]+0x40 = 新 model-id`；
  7. 调 `[newobj+0x14](newobj, id, *(this+0x140), this+0x80, *(this+0x190), *(this+0x194), *(this+0x14)|0x10000000)`；
  8. `FUN_6500ec30(this)` 重算全部槽，`FUN_6500ee60(this)` 解链。

结论：**同一槽后写覆盖前写**（last-write-wins）；多部件合并靠逐槽替换对象；每帧装配顺序为槽下标升序 `0..count-1`（`FUN_6500ec30` 循环 `puVar3 += 2` 即 +8 字节）。

### 每帧装配（`FUN_6500ec30` @ 0x6500ec30）

- 对每槽调 `[slotobj+0x10]()` 取 0x18 个 dword 的包围数据，拷入本地缓冲（每槽 0x18 dword）；调 `_CalcBoundingMesh_12` 合并包围。
- `[this+0x80] = multiply(this+0xc0, this+0x100)`；`[this+0x1b8..0x1c0] → [this+0xb0..0xb8]`。
- 对每槽调 `[slotobj+0x14](slotobj, slotmodel, *(this+0x140), this+0x80, *(this+0x190), *(this+0x194), *(this+0x14)|0x10000000)`。

### 容器字段（`FUN_6500bd50` ctor，vtable 0x6501a6d8）

`this+0x00` vtable；`+0x7c` 槽数；`+0x3c` 槽数组；`+0x20` loader 对象；`+0x14` flags（传参时 `|0x10000000`）；`+0x80`/`+0x140`/`+0xc0`/`+0x100` 矩阵；`+0x190`/`+0x194` 附加参数；`+0x324` 链表节点（`FUN_6500ee60` 解链，node+8 为 next）。

### 研究区既有事实（本轮未重新统计）

- CHX 记录 1,207 条中 88 条声明数量不一致（decoded 1,119 / partial 88）；另有 48 缺失条目。来源：`moxiang-study/Docs/capability-report.md`（A10 行）。

### 盲区（A10）

- 未反编译虚函数实现：模型对象 +0x18/+0x28/+0x2c/+0x34/+0x38、槽对象 +0x10/+0x14/+0xa4/+0xa8、loader +0x10/+0x100/+0x104。
- `SS3DGeometryForMuk.dll`、`SS3DRendererForMuk.dll` 仅做了 token/导入表面检查（Geometry：`.mod/.vch/.vcl/cSTM`；Renderer：`.dds/.tga`），内部实现未读。
- 未采样 clean/异常 CHX 数据，不给出新样本结论。

## A12 — SoundList/BEFF/UI/动作事件与循环/距离/音量

状态：**verified**（SoundLib.dll 层的循环/距离/音量静态处理已证；事件 ID 绑定 **blocked**；事件时序 **hypothesis_only**）

### SoundLib.dll（Miles 封装）

对象大小 0xb4，vtable 0x1001f3d0（`CreateSoundLib` @ 0x10004480 工厂 + `FUN_100011c0` ctor @ 0x100011c0），单例 `_DAT_10025fc0`；ctor 设 `[+0x68] = 0x3f000000`（默认 BGM 音量 0.5f）。

| 字段 | 含义 | 证据 |
| --- | --- | --- |
| +0x04/+0x08/+0x0c | 3D 位置 | `FUN_100011c0` / 3D 封装 |
| +0x10 | 3D 音量 float | `FUN_10003d60` 写入 |
| +0x18 | 3D sample handle | `FUN_100039e0` 起始处读 |
| +0x24 | max_distance | `FUN_10003b70` 写入 param_2 |
| +0x28 | min_distance | `FUN_10003b70` 写入 param_3 |
| +0x2c | loopFlag | `FUN_100039e0` 写入 `[EAX+0x2c] = ECX` |
| +0x60 | 数字驱动/数字设备句柄 | `FUN_10002270` 打开流用 |
| +0x64 | stream handle | `FUN_10002270` 写入；`FUN_100023a0` 关闭 |
| +0x68 | BGM 音量 | ctor 默认 0.5f；`FUN_10002400` 更新 |

- **循环（3D）** `FUN_100039e0(this, loopFlag)` @ 0x100039e0：
  - 先以 `[this+0x28]`、`[this+0x24]` 调 vtable+8（距离），以 `[this+0x10]` 调 vtable+0x14（音量）；
  - `10003a98 MOV dword ptr [EAX + 0x2c], ECX`；`10003a9e CMP dword ptr [EAX + 0x2c], 0x0`；
  - 分支：loopFlag != 0 → `CALL [0x1001f1f0]`（`_AIL_set_3D_sample_loop_count@8`）传 0（无限循环）；loopFlag == 0 → 传 1（播放一次）；
  - 最后 `10003adf CALL [0x1001f1f4]`（`_AIL_start_3D_sample@4`）。
  - 注：Ghidra 在 10003a46 后有字节间隙，以上用 `RawDisasm.java` 强制反汇编取得（`out/raw_3a.log`）。
- **循环（BGM）** `FUN_10002270(this, char* path)`（vtable +0x14）@ 0x10002270：
  - 打开流 `[this+0x64]`（失败走 `AIL_last_error` 返回 7）；
  - `10002344 CALL [0x1001f220]`（`_AIL_set_stream_loop_count@8`）传 (stream, 0) → **恒定无限循环**；
  - 调 vtable+0x1c 设音量（`[this+0x68]`）；
  - `10002376 CALL [0x1001f224]`（`_AIL_start_stream@4`）启动；返回 0。
- **停止 BGM** `FUN_100023a0`（vtable +0x18）：`AIL_close_stream([this+0x64])`。
- **BGM 音量** `FUN_10002400(this, float v)`（vtable +0x1c）：仅当 `DAT_1001f604 <= v <= DAT_1001f848`（0..1）时存 `[this+0x68]=v` 并调 `AIL_set_stream_volume_pan(stream, v, 0x3f000000)`；越界时仍输出调试串 `CMilesSoundLib::SetBGMVolume() over hit the max volume.\n`。
- **3D 音量** `FUN_10003d60(this, float v)`：`v < 0` 或 `v > 1` 走 `int3/assert`；否则 `[this+0x10] = v` 并 `AIL_set_3D_sample_volume(handle, [this+0x10])`。
- **3D 距离** `FUN_10003b70(this, float max, float min)`：要求 `0 <= min <= max`；`[this+0x24]=max`、`[this+0x28]=min`；`AIL_set_3D_sample_distances(handle, max, min)`。
- 其余：`FUN_10003ec0` 在 0x10003f26 调 `AIL_set_3D_sample_file`；mss32 的 34 个导入由 SoundLib.dll 使用（`_AIL_WAV_info` 等）。

### SS3DAudio_muk.dll（COM 3DSound 组件）

- `DllRegisterServer` @ 0x66001800：注册 `DLL 3DSound Engine Component - by yuchi` / `CLSID_4DyuchiAudio` / `ThreadingModel=Apartment`；字符串里大量 DirectSound/DirectMusic GUID。
- `DllCreateInstance` @ 0x66001650：`operator_new(0x28)` → `FUN_660010a0` → 调虚函数 `[*obj+4]` → 返回 HRESULT 0（失败 0x8007000e）。
- `CoAudio::Initialize` @ 0x660020c0、`CoAudio::CreateSoundObject` @ 0x66002180、`CoAudio::Play` @ 0x66002300、`CoAudio::Stop` @ 0x66002320：反编译体是 MSVC SEH 帧（ExceptionList/RtlUnwind 或隐藏 thunk 表 `FUN_66003151[0x1a]`），真实函数体未恢复 → **无法证明事件 ID 如何分派到 SoundLib**。
- `FUN_66002273` @ 0x66002273：在数组（this+0x10，步长 0x14）上按 `entry+4 < key <= entry+8` 做区间查找；role 推断为 ID 区间查找，与 SoundList 的关系未证。

### 事件 ID / SoundList / BEFF / UI / 动作事件

- `module-surface.json`：`target_token_modules` 对 `SoundList`、`.beff`、`BEFF`、`BEFL`、`BSAD`、`.bin` 在 11 个游戏引擎模块里全为空；扫描客户端目录所有 PE，只有 `SoundLib.dll` 自身含 `SoundLib.dll` 字串。
- 结论：**BEFF `#SOUNDNUM` / SoundList `SNDIDX` / UI / 动作事件 → SoundLib 的静态调用链未定位（blocked）**。
- 研究区既有事实（`Reports/audio-event-map.json`，status pass）：SoundList.bin 1675 行 SNDIDX；757 named、918 null placeholder、267 missing、490 resolved（476 wav / 14 mp3）；3264 BEFF 解码，5844 个 `#SOUNDNUM` 引用、399 个唯一 ID、missing_sndidx=0。`Reports/audio-validation.json`：WAV 469 条中 467 解码、2 partial；MP3 12 条 CBR。`Reports/audio-pcm.json`：12 条 MP3 PCM 解码成功（PyAV）。
- 列语义（auxiliary 参考，客户端未独立命名）：`sndidx, file, loop, streaming, min_distance, max_distance, volume`（`audio-event-map.json` → `soundlist.column_schema_auxiliary`）。SoundLib 恰有 +0x2c loop、+0x24 max、+0x28 min、+0x10 volume 字段，**二者的映射为 hypothesis_only**（无直接调用点证据）。
- 精确事件时序、A/V 同步、混音/淡出：**hypothesis_only**，需运行时或完整恢复 SEH 函数体。

### 盲区（A12）

- `CoAudio::*` 真实实现未恢复；SS3DAudio_muk → SoundLib 的调用关系为推断。
- 未反编译 `mss32.dll`；`AIL_*` 语义按导入名与调用参数顺序解释（loop count 0=无限为 Miles 约定）。
- 未运行客户端/未联网；SoundList/BEFF/PCM 数字全部来自研究区报告，本轮未重跑。

## 复现与验证

- Ghidra 工程与脚本：`Saved/AgentScratch/a-chx-audio/`（`run_ghidra.py`、`scripts/DecompileFunctions.java`、`scripts/Probe.java`、`scripts/RawDisasm.java`）。
- 反编译输出：`out/dec_exec_chx1.clean.txt`（A10）、`out/dec_exec_bd50.clean.txt`、`out/dec_soundlib1.clean.txt`（A12）、`out/dec_audio1.clean.txt`（A12）。
- 强制反汇编：`out/raw_3a.log`（AIL loop/start）、`out/raw_2300.log`（BGM loop/start）、`out/dis_aa00.txt`、`out/dis_f07e80.txt`。
- JSON 校验（期望 `OK`）：`py -c "import json;json.load(open(r'Docs/recon/a10.json',encoding='utf-8'));json.load(open(r'Docs/recon/a12.json',encoding='utf-8'));print('OK')"`。

## 下一步

1. 解析 `*(this+0x10)` loader 的 vtable 实现（+0x10/+0xfc/+0x100/+0x104）与模型对象 vtable（+0x18/+0x28/+0x2c/+0x34/+0x38），证明动作/材质槽的数据结构与索引方式。
2. 解析槽对象 vtable（+0x10/+0x14/+0xa4/+0xa8），证明每槽几何/变换如何合并到组合包围体。
3. 恢复 `FUN_66003151` thunk 表（[0x1a] 等）或直接反汇编真实代码区，追出 `CoAudio::CreateSoundObject/Play/Stop` 调用 SoundLib 的入口，再核对 SoundList 列到 SoundLib 字段的映射。
4. 事件时序/AV 同步在拿到运行时观察或完整静态分派证明前保持 hypothesis_only。
