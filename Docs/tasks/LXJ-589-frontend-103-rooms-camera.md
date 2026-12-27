# 任务卡：LXJ-589（character · 登录/选角/创建三场景 103 机位按原作截图复刻）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`6ff147f`（owner 2026-12-27：「服务器列表这个场景的地面和左下角那个酒的牌子好像跟原作不像，视角好像也有点不对。创建角色和选择角色 场景的背景也都完全不对跟原作差别很大，请认真复刻，不要靠猜」）。

## 唯一目标

用 103 源几何 + 原作截图（`Docs/reference/login_flow/01_server_list.png`、`05_char_select.png`、`07_charmake_male.png`）
反推三个界面的真实机位，并让三个场景的背景都落进正确的 103 房间：
1. `L_Login`：原作 01 是远距离长焦（FOV≈50.6）而非旧的正对 FOV70 近景；用 酒 布幌四角 + 门板
   「酒 / 店」两菱形质心共 6 点做射影拟合（`Saved/scratch/lxj589_fit_login2.py`，cost 94.3、残差 ≤4px），
   机位 `(19621.267,-896.823,419.001) yaw -98.946 pitch 5.916 fov 50.648`。旧相机离门太近导致地面露出过多、 
   酒幌过大过低。同时发现 `ACameraActor` 默认自动曝光偏置 +1.0 EV 把外景洗白；登录相机加
   -0.65 EV / 7600K / 饱和度 1.15 的暖调校准（CameraComponent 的 post_process_settings），并由 checker 断言。
2. `L_CharSelect`：原作 05 是 103 左房间（`floor00`）的高斜俯视：左上楼梯、中红坛架、右高木架、右大柱+灯笼、
   前景桌凳。机位 `(1920,-1013,420)` 看向 `(2237.4,-1894.9,71.4)`、FOV50；角色站位改到左房间
   `(2200,-1950,0)`，朝向仍自动面向相机。
3. `L_CharMake`：原作 07 是 103 右房间（`floor01`）：满墙格子窗 + 中左大柱 + 吊灯笼 + 桌凳。
   预览站位 `(3660,-1992,0)`，`OrbitYaw -62.5 / OrbitPitch -6 / CharacterYaw -152.5`，
   自动取景把相机放到约 `(3440,-1600,150)`，看向西南；不再露天/露空地。

## 允许修改

- `Tools/build_creation_scene.py`（三场景机位/站位/登录相机后处理常量与 builder）
- `Tools/login_scene_check.py`、`Tools/select_scene_check.py`、`Tools/charmake_scene_check.py`（断言新常量 + 登录 PP）
- `Source/LingXuJie/LXJFrontEndModes.cpp`（`SelectCharSpot`、Select 相机 fallback、`ALXJCharMakeGameMode::StartPlay` 的固定镜头参数；常量改动，类布局不变）
- `Docs/tasks/LXJ-589-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`

## 禁止

- 不改 103 arch/贴图/地面材质/光照资产几何；不改 UI 贴图/锚点/字体；不改角色网格/材质。
- 不新增 UPROPERTY/UFUNCTION/UCLASS，不开新关卡、不换 GameMode、不删检查/不放宽阈值。
- 不把「机位拟合」说成「像素级复刻」：地面近景石沿与花瓣、原作四名就座角色仍未复刻（见盲区）。
- 不触碰用户未跟踪的 `Assets.zip` / `Content.zip`。

## 执行步骤

1. 读 `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节、`Docs/reference/login_flow/` 三张原作图。
2. 用 103 源几何/贴图/顶点反查：左房间=楼梯+坛架（05），右房间=格子窗+大柱+灯笼（07）；登录用 6 点射影拟合。
3. 改 `Tools/build_creation_scene.py` 与 `LXJFrontEndModes.cpp` 的常量/站位 -> `Tools/live_compile.ps1`（Live Coding succeeded）。
4. 重建三图：`bash Tools/uepy.sh Tools/build_login_scene.py` / `build_select_scene.py` / `build_creation_scene.py`（L_CharMake），均 PASS。
5. PIE 截图对比：`Saved/Screenshots/LXJ589_pie_login_pp.png`（登录，暖调后）、`LXJ589_pie_select.png`、`LXJ589_pie_charmake.png`。
6. 三 scene check PASS、log_scan RESULT 0、preflight ready、audit_tooling clean；收尾回 `L_ReplicaMap17` 默认观察位。

## 验收命令与期望

```powershell
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1            # Live coding succeeded（若已编可跳过）
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py
# 期望：LOGIN_SCENE: PASS failures=0 | level=L_Login ... camera=LoginSceneCamera(PLAYER0) actors=62（含 PP 断言）
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py
# 期望：SELECT_SCENE: PASS failures=0 | level=L_CharSelect ... camera=SelectSceneCamera(PLAYER0) actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0 | level=L_CharMake ... actors=65 base_slots=7 preview=True
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh                    # RESULT: 0 problem(s) worth reading
py Tools/preflight.py                                                     # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh               # RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：三张地图的相机位置/朝向/FOV/角色站位由 builder + C++ 定义并经 scene check 与 PIE 截图核对；
  登录相机曝光/色温/饱和度已写入资产并由 checker 断言；所有机位常量都有几何/截图依据。
- 盲区：① 登录近景地面仍缺原作底部的石沿/满铺落花（103 没有对应可确认的资产，未凭空造），
  地面贴图偏白粉 vs 原作灰石板（仅靠曝光校正，材质未改）；② `L_CharSelect` 运行时若有存档只站 1 名角色，
  原作是 4 名就座角色（姿势/座位逻辑是独立功能，不在本卡）；③ `L_CharMake` 缺原作前景木栏杆与
  更多灯笼细节；④ 未重烤 Shipping、未跑 RunTests（本轮只改常量/检查，已有 PIE 与三 check 证据）；
  ⑤ 未验证非 1440×900 分辨率；Shipping 已重烤（FULL COOK 0 error/0 warning、BUILD SUCCESSFUL、PACKAGE FRESH），但未真启动新包走启动器链路。

## 止损

同一问题两轮无新证据就停，写卡点报告；不改阈值/删检查/绕官方路径；不重启编辑器，用 Live Coding。

## 交接

- 完成后更新 `Docs/NEXT-SESSION.md` 与 `Docs/workflow/current.json`，工作提交后用 `py Tools/handoff.py --spec Saved/scratch/handoff_lxj589.json`。
- 最终编辑器必须回 `L_ReplicaMap17` 默认观察位（8950,-6200,3900 yaw 0 pitch -2）。

## 结果（≤5 行）

- 提交见 `git log`（三场景机位/站位 + 登录暖调 PP + check 断言）；指针由 handoff 记录。
- 验收：三 scene check PASS；PIE 截图三张见 `Saved/Screenshots/LXJ589_pie_*.png`；`log_scan` RESULT 0、`preflight` ready、`audit_tooling` clean。
- 盲区如实记录：登录石沿/落花、选角多角色就座、创建前景栏杆未做；Shipping 已重烤且 FRESH，未真启动新包。
