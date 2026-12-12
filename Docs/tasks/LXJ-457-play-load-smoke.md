# 任务卡：LXJ-457（播放/加载冒烟）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`ready`；基线提交：`22d3a82`。派发依据：`Docs/workflow/current.json` 的
> `owner_instruction` 可选项 ①，owner 于 2026-12-12 回“按建议继续”。
> 交接预算：默认不超过 15 行，完整证据写磁盘并给路径。

## 唯一目标

在**运行时**（PIE）对 LXJ-454/LXJ-455 导入的两棵复刻资产树做一次冒烟：

1. **加载**：账本里的 7,135 个 `Texture2D` 与 467 个 `SoundWave` 都能被 `unreal.load_asset` 取到，
   类正确、尺寸/时长/声道/采样率有效（`LOAD_FAILED: 0`）；
2. **播放**：467 条音频在 PIE 世界里每条都能 `SpawnSoundAtLocation(volume=0)` 得到
   `UAudioComponent` 且 `is_playing()` 为真、随后 `stop()` 成功（`PLAY_FAILED: 0`）。

**不声明**事件映射、循环、音量、空间化、SoundClass、压缩或 cook 后行为；不改任何资产。

## 先读

- `Docs/workflow/current.json`、`Docs/tasks/LXJ-455-wav-pcm-import.md` 结果节（`R` 模型与盲区）。
- `Docs/REPLICA-ASSETS.md` §5（没有声明什么）/ §7（已核实/待核）。
- `Docs/UE5-AUDIO.md` §1.3（`play_sound_at_location` 的 `rotation` 是必需参数）/ §三（两条播放路）。

## 官方 UE 机制三问（实现前必须按官方做）

1. **官方机制/源码位置**：
   - 资产加载：`UObjectGlobals::LoadObject`（Python 暴露为 `unreal.load_asset`）；
     之前只用资产注册表查过账（`AssetRegistry.get_assets_by_path`），**从未真正反序列化过**。
   - 播放：`UGameplayStatics::SpawnSoundAtLocation`
     （`Engine/Source/Runtime/Engine/Private/GameplayStatics.cpp:1732`），返回 `UAudioComponent*`
     （`GameplayStatics.cpp:1761 FAudioDevice::CreateComponent` → `:1766 SetVolumeMultiplier` → `Play`），
     可用 `IsPlaying()`（`AudioComponent.cpp:1244` → `IsActive()`）观测，`Stop()` 结束。
   - PIE 世界：`UUnrealEditorSubsystem::GetGameWorld`
     （`Engine/Source/Editor/UnrealEd/Public/Subsystems/UnrealEditorSubsystem.h:52`，`UFUNCTION(BlueprintCallable)`），
     Python：`unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()`。
2. **官方叫什么**：`unreal.load_asset`、`unreal.GameplayStatics.spawn_sound_at_location`、
   `unreal.AudioComponent.is_playing` / `stop`、`UnrealEditorSubsystem.get_game_world`、
   PIE 起停用 MCP `EditorToolset.EditorAppToolset.StartPIE/StopPIE`。
3. **我们与官方的差**：454/455 的验收全是**导出口径**（`USoundExporterWAV` / 贴图源 mip0），
   从未在引擎里真正加载过贴图、也从未创建过 ActiveSound。**“导出正确”不等于“能加载、能播”。**

## 允许修改

- 新增 `Tools/replica_load_smoke.py`、`Tools/replica_play_smoke.py`（纯 stdlib + `unreal`）。
- `Saved/scratch/**`（PIE 参数、探针脚本、日志）。
- `Docs/tasks/LXJ-457-play-load-smoke.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。

## 禁止

- 不改 `Content/` 任何资产属性、不改 `Source/`、不改关卡/材质/音频设置、不改阈值。
- 不生成 SoundCue、不改音量/衰减/SoundClass、不把 `volume=0` 说成“听过”。
- 不保存关卡（PIE 里 spawn 的临时 Actor 不得进 `.umap`）；不关编辑器。
- 不播放可听声音（`volume_multiplier=0.0`），避免打扰正在看画面的 owner。
- 不扩大任务：事件映射、循环、cook/打包核对、MP3 都不在本卡。
- 同一问题两轮没有新证据就停；不得用“跳过失败条目/改期望值”掩盖。

## 执行步骤

1. **前置门禁**：`py Tools/preflight.py` 不是 `blocked`；`bash Tools/uepy.sh Tools/replica_assets_audit.py`
   仍 `REPLICA_ASSETS: PASS`（账本未漂移）；MCP 可用、PIE 未开。
2. **加载冒烟（编辑器世界，只读）**：`replica_load_smoke.py` 按 454/455 账本逐条 `unreal.load_asset`：
   - `Texture2D`：类正确 + `blueprint_get_size_x/y > 0`；
   - `SoundWave`：类正确 + `get_duration() > 0` + `num_channels > 0` + `sample_rate > 0`；
   - 分批（`Saved/ReplicaSmoke/command.json` 的 `limit`）打印进度并累计失败清单（前 5 条），
     结束时按账本汇总 `LOAD_TEXTURES / LOAD_SOUNDS / LOAD_FAILED`。
3. **起 PIE**（MCP，`bSimulate: true`，`warmupSeconds: 4`），确认
   `get_game_world()` 非空且 `world.is_game_world()`。
4. **播放冒烟**：`replica_play_smoke.py` 取 PIE 世界，逐条账本音频
   `spawn_sound_at_location(world, sound, loc, rot, volume_multiplier=0.0)`：
   组件非空 → `is_playing()` 为真 → `stop()` → `destroy_component()`；记录失败清单。
   位置用关卡默认观察点附近，不移动相机、不生成存档对象。
5. **收尾**：`StopPIE`；确认 `get_game_world()` 为空；`bash Tools/uepy.sh Tools/reset_view.py`
   把编辑器视口还原到默认位（`VIEW: camera now`）；`bash Tools/log_scan.sh` 期望 `RESULT: 0`。
6. **交接**：写本卡结果 + `Docs/NEXT-SESSION.md` 第 478 节 + `current.json`，`git commit`。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready

bash Tools/uepy.sh Tools/replica_assets_audit.py
# TEXTURES: 7135   REGISTRY: 7135   MISSING: 0   EXTRA: 0   WRONG_CLASS: 0   DUPLICATE_NAMES: 0
# AUDIO: 467   REGISTRY: 467   MISSING: 0   EXTRA: 0   WRONG_CLASS: 0   DUPLICATE_NAMES: 0
# REPLICA_ASSETS: PASS

# 加载冒烟（command.json: {"mode":"load","limit":250}，循环到 DONE: true）
bash Tools/uepy.sh Tools/replica_load_smoke.py
# LOAD_TEXTURES: 7135/7135   LOAD_SOUNDS: 467/467   LOAD_FAILED: 0
# LOAD_SIZES_INVALID: 0   LOAD_DURATIONS_INVALID: 0
# LOAD: PASS

# PIE（参数与期望见 Docs/UE5-Gotchas.md 的 StartPIE 条）
py Tools/mcp.py --toolset EditorToolset.EditorAppToolset --tool StartPIE \
    --args-file Saved/scratch/pie_args.json --out-file Saved/scratch/pie_start.json

bash Tools/uepy.sh Tools/replica_play_smoke.py
# PIE_WORLD: /Game/Maps/LingXuJie.LingXuJie:PIE   IS_GAME_WORLD: True
# PLAY_SOUNDS: 467/467   PLAY_FAILED: 0   PLAY_NOT_STARTED: 0   STOP_FAILED: 0
# PLAY_VOLUME: 0.0 (silent, ActiveSound only)
# PLAY: PASS

py Tools/mcp.py --toolset EditorToolset.EditorAppToolset --tool StopPIE \
    --args-file Saved/scratch/pie_stop_args.json --out-file Saved/scratch/pie_stop.json

bash Tools/uepy.sh Tools/reset_view.py
# VIEW: camera now (8950.0, -6200.0, 3900.0) yaw 0.0 pitch -2.0

bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
```

失败时保留真实 FAIL 与计数；不得删行、不得改期望值。

## 覆盖范围与盲区

- 覆盖：7,135 张贴图在引擎里可反序列化且尺寸有效；467 条音频可反序列化、时长/声道/采样率有效，
  并能在 PIE 游戏世界创建 ActiveSound（`IsPlaying()`）后停止；PIE 起停与相机还原干净。
- 盲区：**音量 0 = 没有听感验证**，只证明 ActiveSound 被建立（音频设备静音时 `IsPlaying()` 仍可能为真）；
  cook/打包后的资产与音频未核对（编辑器加载 ≠ 打包加载）；事件映射/循环/音量/空间化/SoundClass
  仍未声明；编辑器压缩（BINKAA）与流式加载行为不在本卡；未做长时间播放/并发声部压力。
- 前置失败（账本漂移、PIE 起不来）→ 记卡点报告，不硬闯。

## 止损

同一问题两轮没有新证据就停：写卡点报告（官方路径、命令、证据、怀疑原因 A/B/C）。
**PIE 必须停在结束态**；若播放冒烟导致崩溃，先记录崩溃目录再决定，不得反复重启编辑器。

## 交接

- 完成后更新 `Docs/NEXT-SESSION.md` 最新节 + `Docs/workflow/current.json`，再 `git commit`；
  未提交不算完成。
- 只返回：提交号、改动文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（2026-12-12 完成）

**状态：完成（两项冒烟都 PASS）。** 新增 `Tools/replica_load_smoke.py`（可续跑加载冒烟）与
`Tools/replica_play_smoke.py`（PIE 静音播放冒烟）；资产、关卡、材质、相机、窗口均未改。

### 实测（可复制，均已实跑）

```bash
bash Tools/uepy.sh Tools/replica_load_smoke.py
# CHUNK: 7352 rows (250..7601) in 26.22s   next 7602/7602
# LOAD_TEXTURES: 7135/7135   LOAD_SOUNDS: 467/467
# LOAD_FAILED: 0   LOAD_SIZES_INVALID: 0   LOAD_DURATIONS_INVALID: 0
# LOAD: PASS
# 复跑（游标已在末端）：CHUNK: 0 rows (already complete) → 同样 LOAD: PASS

py Tools/mcp.py --toolset EditorToolset.EditorAppToolset --tool StartPIE \
    --args-file Saved/scratch/pie_args.json          # bSimulate=true, InViewPort, warmup 4s
bash Tools/uepy.sh Tools/replica_play_smoke.py
# PIE_WORLD: /Game/Maps/UEDPIE_0_LingXuJie.LingXuJie   IS_GAME_WORLD: None   PIE_NAME_CHECK: True
# PLAY_SOUNDS: 467/467   PLAY_FAILED: 0   PLAY_NOT_STARTED: 0   STOP_FAILED: 0
# PLAY_STATE_PLAYING: 467   AFTER_STOP_STOPPED: 467
# PLAY_VOLUME: 0.0 (silent, ActiveSound only)   PLAY_SECONDS: 0.01
# PLAY: PASS

py Tools/mcp.py --toolset EditorToolset.EditorAppToolset --tool StopPIE \
    --args-file Saved/scratch/pie_stop_args.json
bash Tools/uepy.sh Tools/reset_view.py          # 日志行 VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2
powershell -ExecutionPolicy Bypass -File Tools\Status.ps1
# level /Game/Maps/LingXuJie | camera 8950, -6200, 3900 yaw 0 pitch -2.0 | default view: yes
bash Tools/log_scan.sh      # RESULT: 0
py Tools/preflight.py       # PREFLIGHT: ready
```

截图：`Saved/Screenshots/lxj457_default_view.png`（默认观察位、红牌坊在画面中央，证明 PIE 已停、
相机已还原）。PIE 起停均用 MCP，结束后 `get_game_world()` 为 None。

### 与卡片的偏差（都有实测证据）

1. **`IS_GAME_WORLD` 在 5.8 Python 里取不到**：`UWorld.is_game_world()` 没有暴露
   （`hasattr` 为 False，`get_editor_property("world_type")` 抛异常），所以该字段打印 `None`，
   改由 `PIE_NAME_CHECK: True`（世界路径含 `UEDPIE_`）作为 PIE 判据。
2. **`UAudioComponent::destroy_component()` 是 K2 包装**：Python 签名要求一个 `object` 参数
   （`destroy_component(object)`），不传会 `TypeError`。实测 `component.destroy_component(component)`
   后 `is_valid=False`；**不要销毁 `get_owner()`**——5.8 里 `spawn_sound_at_location` 的组件挂在外观
   为 `WorldSettings` 的 owner 上，销毁 owner 会碰 WorldSettings。
3. **播放耗时 0.01 s 不是“没跑”**：同一条 `Ch_Fly` 单播探针 `is_playing=True / play_state=PLAYING`，
   0.25 s 后仍 True，`stop()` 后变 False/STOPPED；10 次 spawn 实测 0.001 s。`Play()` 只是把
   ActiveSound 交给音频设备（`AudioComponent.cpp:922 AddNewActiveSound` → `:928 SetActiveFlag`），
   真正混音在音频线程，所以耗时小是正常的。
4. **PIE 前先显式打开 `/Game/Maps/LingXuJie`**：编辑器启动落在 `L_Character`（默认图），
   本卡用 `EditorLoadingAndSavingUtils.load_map` 换成项目关卡，再冒烟；没有保存任何关卡。
5. **`command.json` 仍是入口**：`Tools/uepy.sh` 不转发 argv，`Saved/ReplicaSmoke/command.json`
   里写 `{"mode":"load","limit":N}`；`limit:0` = 一次跑完（实测 27 s 可接受）。
6. **本卡额外改了一处文档**：`Docs/REPLICA-ASSETS.md` §4/§5/§7——它的「播放/PIE 实测 = 未做」
   已过时，补上冒烟命令与新状态（否则文档会与实测矛盾）。

### 覆盖与盲区

- 覆盖：7,135 个 `Texture2D` 与 467 个 `SoundWave` 都能被引擎反序列化；贴图尺寸 >0、音频
  时长/声道/采样率有效；467 条音频都能在 PIE 游戏世界建立 ActiveSound（`PLAYING`）并 `stop()`
  回到 `STOPPED`；PIE 起停、相机还原、日志门禁均干净。
- 盲区：**`volume=0` 没有听感**（音频设备静音时 `IsPlaying()` 仍可能为真，但 `stop()` 前后
  状态变化证明组件确实在播）；cook/打包后的加载与播放未核对；事件映射/循环/音量/空间化/
  SoundClass 仍未建立；编辑器压缩（BINKAA）与流式/并发声部压力未测。

