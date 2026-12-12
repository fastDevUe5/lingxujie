# LXJ-461 删除死掉的 HDRI 天空路径（2026-12-12）

- 状态：**已完成**
- 触发：LXJ-459 的 cook 有 4 条警告，全部来自 `M_Sky_HDRI` 的 SM6 shadermap 编译失败，
  `Default Material will be used in game`。
- 提交：见 `Docs/NEXT-SESSION.md` 第 484 节。

## 唯一目标

让 cook 不再有这 4 条警告，并且**不改变关卡画面**。

## 结论（先给答案）

不是 shader 写坏了，是**死资产**：

1. `.hdr` 被导入成 **`TextureCube`**，而 `TextureSample` 的 `Coordinates` 没接线；
2. 引擎判定用的是纹理资产类型（`MaterialExpressions.cpp`: `TextureType = Compiler->GetParameterType`，
   `MCT_TextureCube` + 未接 `Coordinates` → `UVW input required for cubemap sample`）；
3. Python **修不了**：`Coordinates` 是 protected（读写都报错）、`connect_material_expressions`
   对没有 `Outputs` 数组的节点返回 False、`MaterialSamplerType` 里没有 cube 值；
4. 关卡里**没有** `SM_SkyDome`（307 个 actor 全查），`M_Sky_HDRI` 引用数 **0**，
   `build_sky()` 在 `build_level.py` 里**从未被调用**。

所以修法 = 删掉死路径，而不是造一个能编译的 cube 材质。

## 允许改的文件

- `Content/Materials/M_Sky_HDRI.uasset`（删）、`Content/Textures/hdri/belfast_sunset_puresky.uasset`（删）
- `Tools/build_level.py`（删 `ensure_hdri_texture` / `make_sky_material` / `build_sky`）
- `Docs/UE5-Gotchas.md` #39、`Docs/REPLICA-ASSETS.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`

**不许**：动 `SkyAtmosphere` / 体积云 / `SkyLight` 参数、动 `LingXuJie.umap`、重启编辑器。

## 可复制验收

```powershell
# 1. 资产已删（在编辑器里跑）
bash Tools/uepy.sh Saved/scratch/remove_dead_sky.py
# 期望：delete material -> True | exists now: False；delete texture -> True | exists now: False

# 2. 构建器语法与调用点
py -m py_compile Tools/build_level.py        # 期望：exit 0
# 期望：Tools/ 下再无 ensure_hdri_texture / make_sky_material / build_sky 的调用

# 3. cook 复跑（这是 LXJ-459 那 4 条警告的原始现场）
& "C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun `
    "-project=C:\Users\tk\Desktop\lingxujie\LingXuJie.uproject" -noP4 -platform=Win64 `
    -clientconfig=Shipping -skipbuild -cook -utf8output
# 实测：BUILD SUCCESSFUL；LogInit: Display: Success - 0 error(s), 0 warning(s)
#       M_Sky_HDRI 出现 0 次；Failed to compile Material 出现 0 次；cook 67.9 s

# 4. 画面没变（同机位自带相机参数截图）
py Tools/mcp.py --toolset "EditorToolset.EditorAppToolset" --tool "CaptureViewport" `
    --args-file Saved\sky_args.json --out-file Saved\Screenshots\sky_after.txt
# 实测：sky_before.png / sky_after.png 同机位；只有体积云在动，天空与布景一致
```

## 覆盖与盲区

- 覆盖：cook 阶段的材质警告（LXJ-459 报的就是这个阶段）、资产引用、构建器调用点、同机位画面。
- 盲区：**没有**跑 `-stage -pak -archive`，整包没有重出（打包链路本身由 LXJ-459 验过）；
  `RunUAT` 的 cook 只做 cook，不证明 pak 里的内容；
  没有验证"以后要上 HDRI 天空"的新方案（需要 C++ 连 protected 输入，或改走 SkyLight cubemap）。

## 止损

同一个 cook 警告连续两轮没消就停下重推，不要靠改材质参数硬试。
