# 创建角色界面：官方推荐做法（引擎源码核实）

> 为什么写这份：本会话在"面板看不见 / 角色挂不上头 / 取景反复"上绕了很多圈。
> 下面每条都标了引擎源码位置，结论是**官方有现成机制，我们绕的是自己的路**。

## 1. 界面面板：官方主推 UMG，Canvas HUD 是简化路径

| 做法 | 官方位置 | 适用 |
| --- | --- | --- |
| **UMG（`UUserWidget` + Widget Blueprint / C++ 子类）** | `UMG/Public/UserWidget.h`，编辑器里就是 Widget Designer | **官方主推**：布局、DPI 缩放、动画、输入焦点、本地化都现成 |
| `AHUD::DrawHUD` + `FCanvasTextItem/FCanvasTileItem`（本项目现在用的） | `Engine/Classes/GameFramework/HUD.h` | 官方定位是"简单叠加层"（血条/调试字），**没有布局系统、没有焦点、DPI 要自己算** |
| `UWidgetComponent`（把 UMG 放进 3D/场景里） | `UMG/Public/Components/WidgetComponent.h:214 SetWidget`、`:338 SetWidgetClass`、`:344 SetWidgetSpace` | 需要"面板在场景里、编辑器视口也看得见"时用它 |

**对本项目的含义**：面板要"在编辑器里也看得见"，官方做法是 `UWidgetComponent` 挂一个 UMG 面板；
要让面板永远只在游戏画面（屏幕空间），就是现在这样，但**编辑器视口永远看不到它**——这两者不可兼得，
所以必须先定 A（屏幕 HUD）/ B（场景内 Widget）。（AGENTS 要求"玩法逻辑不进蓝图"，UMG 只做表现、逻辑仍在 C++，不违背。）

## 2. 角色分部件（发型/脸/武器）：官方是 Leader / Follower Pose

`Engine/Classes/Components/SkinnedMeshComponent.h:1884`

```cpp
ENGINE_API void SetLeaderPoseComponent(USkinnedMeshComponent* NewLeaderBoneComponent,
                                       bool bForceUpdate = false, bool bInFollowerShouldTickPose = false);
// :1886 SetMasterPoseComponent 是 5.1 起的废弃别名
// :1890 GetFollowerPoseComponents() 取回跟随者
```

**这就是我们"头发/脸挂不到头"的官方答案**：不要手工算骨头偏移，
把**身体组件设为 Leader**，头发/脸组件 `SetLeaderPoseComponent(BodyMesh)`，
它们就**直接复用身体的动画姿态**（同一骨架、各自网格）。

本会话之前做的是"attach 到 Bip01-Head + identity 相对变换"，那是自己拼的近似法——
官方机制不需要知道头骨在哪。

## 3. 角色预览：两种官方做法

| 做法 | 官方位置 | 说明 |
| --- | --- | --- |
| **独立场景 + 相机**（本项目现在这样） | 关卡 + `UCameraComponent` | 最简单，光影/材质都是真实渲染；原作的 `CCharMake` 也是这套（独立状态 + 专用相机） |
| **SceneCapture2D → RenderTarget → 画到 UMG** | `Engine/Classes/Components/SceneCaptureComponent2D.h:80 TextureTarget`、`:288 CaptureSceneDeferred()`、`:299 CaptureScene()` | 预览要"嵌在界面里"（比如小窗口）时用；UI 里当图片画 |

## 4. 因此的推荐（按官方）

1. **面板**：如果要求编辑器可见 → `UWidgetComponent` + `UUserWidget`；如果只要游戏内 → UMG 全屏（替掉 Canvas HUD）。
   两者都比手绘 Canvas 省事且官方长期维护。
2. **角色分部件**：`SetLeaderPoseComponent`，不要手工挂骨。
3. **场景**：保持"独立关卡 + 相机"（与原作一致），不需要 SceneCapture。
4. Canvas HUD 只保留给血条/伤害数字这类简单叠加（现有 `ALXJHUD` 正好是这类）。

## 5. 需要人拍板的一件事

**面板走 UMG（A：屏幕空间；B：`UWidgetComponent` 场景内）** —— 这决定编辑器视口里能不能看到面板。
定了之后，实现是"新建一个 UWidget + 一个 C++ 数据绑定"，比继续手绘 Canvas 快。
