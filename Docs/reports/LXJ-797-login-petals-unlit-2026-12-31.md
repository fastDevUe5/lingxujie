# LXJ-797 · L_Login 花瓣材质：不是缺 alpha，而是被 DefaultLit 压暗

> 原资产修改：`否`
> 日期：2026-12-31
> 范围：仅新客户端消费端（`Tools/build_creation_scene.py` 与新建 UE 材质资产）；原版 CN2025/2026 资产、新客户端原共享母材质未改。

## 结论

1. **固定源 `flower00` 没有透明通道可用，原版 2025 渲染器也没有颜色键/亮度转 alpha 路径。**
   `Map/flower00.dds` 是 128×128 DXT1，16,384 个像素的 alpha 全为 255；`103.stm` 中
   `flower00.TGA` 的 `dwDiffuse=flower00.TGA`、`opacity=''`、`dwFlag=1`、`fTransparency=0.0`。
   `SS3DRendererForMuk.dll` 的材质组装函数 `FUN_64011f80`（0x64011f80）把颜色 alpha 设为 1.0、
   `dwAlpha` 初值 0xff；`dwFlag & 1`（FILTER）分支写入 `0x02000000 | (uint8)((1-fTransparency)*255)`，
   低字节等于 0xff 时又把 `dwAlpha` 归回 0xff。`fTransparency=0` 正是这个分支，得到不透明 0xff。
   绘制侧 `FUN_6400ac40`（0x6400ac40）只按全局 alpha 设 blend；`param & 0x10000000` 时启 alpha test / 调 blend，
   并没有把颜色亮度转 alpha 的分支。渲染器所有 `SetRenderState` 调用点也没有颜色键使能状态。
2. **黑底是未被 UV 使用的背景。** `login_flower03.gltf` 的 1150 个顶点：
   正确 V 方向下 UV 全部落在粉色花瓣区，落到黑底的顶点数是 0；把 V 翻转后才有 150 个顶点落入黑区（面积 2.38%）。
   `Tools/original_import/p1_uv_orientation_check.py` 读回 UE 导入的 glTF 拓扑/UV 与源 glTF 一致，
   所以不是 UE 二次翻 V，更不是 texture flag 被导入器丢掉。
3. **看到的黑紫花瓣是 DefaultLit 的受光结果，不是 alpha。** `M_LZ_103_PROP_FLOWER00` 原本挂在
   共享 `M_Moxiang_Building`（DefaultLit）下；薄花瓣/背面受阴影和法线影响，同一张亮粉贴图变成黑紫色。
   改为客户端自建 **Unlit** 独立母材质后，近距离所有花瓣恢复亮粉；没有改共享母材质，没有改贴图/几何。

## 改动

- `Tools/build_creation_scene.py:179`：`FLOWER_PETAL_TEXTURES = {"flower00.tga"}`、`FLOWER_PETAL_MASTER = "M_LZ_103_PROP_UNLIT"`。
- `Tools/build_creation_scene.py:869`：新增 `flower_petal_master()`：官方 `Material` 资产，
  TextureSampleParameter2D `BaseTex` → `MP_EMISSIVE_COLOR`、`MSM_UNLIT`、`BLEND_OPAQUE`、two-sided，
  并设置 `used_with_skeletal_mesh=True`（25 个 static + 7 个 skeletal flower 共用）。
- `Tools/build_creation_scene.py:838`：`prop_material_for()` 对 `flower00` 将该材质实例重新 parent 到
  `M_LZ_103_PROP_UNLIT`；只影响引用 `M_LZ_103_PROP_FLOWER00` 的花瓣，不影响其它 props 或共享母材质。
- `Tools/build_creation_scene.py:501`：`ensure_skeletal_usage()` 接受 `Material` 母资产（设 usage），
  `MaterialInstanceConstant` 仍走原 `set_material_instance_parent` 分支。首次构建该处类型不对，已修正后重建 PASS。
- `Source/LingXuJie/LXJFrontEndModes.cpp`：在 `ALXJLoginGameMode::Tick` 真正创建 `ULXJLoginWidget`
  之后增加**仅用于验证的 dormant 命令行钩子** `-LXJAutoShot=<绝对 PNG 路径>`，延时 2.5 秒后调用
  `FScreenshotRequest::RequestScreenshot(path, true, false)`。不带该参数时完全不生效，不改变正常游戏行为。
  最初误加在 `LXJGameMode.cpp`；实测 `L_Login` 用的是 `ALXJLoginGameMode`，该文件已回退、无残留 diff。

## 验证与期望输出

| 命令 | 期望 |
| --- | --- |
| `bash Tools/uepy.sh Saved/AgentScratch/lxj750_rebuild_login.py` | `LOGIN_SCENE_BUILD: PASS`（已保存 `L_Login.umap` 与 `M_LZ_103_PROP_UNLIT` / `M_LZ_103_PROP_FLOWER00`） |
| 编辑器 `CaptureViewport` 近景（无 UI） | `Saved/AgentScratch/petals_close_unlit.png`：全部花瓣亮粉，无黑紫；对照 `Saved/AgentScratch/petals_close_current.png` 的黑紫花瓣 |
| 引擎 HighResShot（PIE，1280×722，无 UMG） | `Saved/Screenshots/LXJ797_pie_login_petals.png`：外景正常、没有黑紫花瓣；日志 `LXJ797_SHOT: saved ... (1280 x 722)` |
| `bash Tools/log_scan.sh` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)` |
| `py Tools/preflight.py` | `PREFLIGHT: ready` |
| `py Tools/check_package_freshness.py` | 本次材质/关卡改动后先 `PACKAGE STALE`，Shipping 重烤后为 `PACKAGE FRESH` |
| 最终 Shipping 重烤后 `py Tools/check_package_freshness.py` | `PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 1.7 min)` |
| `powershell -ExecutionPolicy Bypass -File Saved/AgentScratch/lxj797_ship_autoshot.ps1` | 真启动 Shipping：`SHIP pid=22412`；引擎内截图 `SHOT ok bytes=2361530 path=.../Saved/Screenshots/LXJ797_packaged_login.png`；`exit=0` |
| `Saved/Screenshots/LXJ797_packaged_login.png` | 1440×900 彩色，含完整 UMG 登录/服务器列表界面与场景；无黑紫花瓣；非桌面抓屏 |

## 归因与剩余盲区

- **新客户端自定义**：Unlit 独立母材质是按“固定源贴图不透明度=1、黑底不被 UV 采样”的事实做的消费端呈现；
  没有把它写成“原版 Unlit”或“原版有 alpha”。
- 2026 登录参考图里是大片飘落花瓣，而固定源 103 的 32 个 flower 道具尺寸很小、数量稀疏；材质修正只解决
  “亮粉变黑紫”的着色归因，**不能补齐参考里的大花瓣数量/尺寸/飘落粒子**。后者属于场景布置或 2026 资源/特效差异；
  2026 `Map.pak` 仍被 `MHClient-Connect.exe` 占用（blocked，不绕过、不改写）。
- 全屏抓取方式（屏幕 BitBlt）被用户桌面的其它全屏窗口覆盖，`PrintWindow` 抓 PIE 浮窗又为灰度，均未作为验收证据。
  最终 Shipping 包的真实启动验收使用引擎内 `FScreenshotRequest`（bShowUI=true）直接落盘：`LXJ797_packaged_login.png`
  含 UMG，不受桌面遮挡影响。Shipping 配置 `Config/DefaultEngine.ini:56` 为 `bLogFiles=False`，`-log` / `-abslog`
  均不落日志文件；因此本项只以进程、退出码与 PNG 为证据，不把“无日志”写成已验证的日志验收。
