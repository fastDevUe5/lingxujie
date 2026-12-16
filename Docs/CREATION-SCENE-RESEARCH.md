# 创建角色界面：原作怎么做的 + 我们这张图里那间屋子在哪

> 状态（2026-11-29 23:05）：**研究结论**。上一轮我靠"猜机位"去撞房间，已全部清掉（见第 5 节），
> 这里先把证据摆齐，再按坐标一次摆对。
>
> **2026-12-16 LXJ-492 实测更新**：A 聚落 8 组 + 103 平地形已装入 `L_CharMake`（`CHARMAKE_SCENE: PASS`）。
> 角色/stand-in 最终取 engine **(2000, -2750, 0)**（wall01 红窗墙前）；第 3 节原建议的几何中心
> `(2650, -1800)` 在 PIE 里只看到天空/暗墙。相机保持 owner 2026-12-01 的固定机位决定（未恢复竖直旋转/滚轮）。
> 参考裁切 `Docs/reference/charmake_front.png` 里的浅色墙/招牌未核对；本次落地的是 A 聚落红窗墙。

## 1. 原作是一个独立的游戏状态，不是弹窗

`client_src/tw/[Client]MH/CharMake.cpp`：

```cpp
class CCharMake : public CGameState          // 独立状态
BOOL CCharMake::Init(void* pInitParam) {
    m_imageLoginBarTop.LoadSprite("image/2D/login_bar00.TIF");    // 上下装饰条
    if (MAP->IsInited() == FALSE) MAP->InitMap(103);              // ← 载哪张图
    CreateCharMakeDlg();                                         // ← 右下角面板
    CHARMAKEMGR->Init();
    CHARMAKEMGR->CreateNewCharacter(&g_v3CreatePos);             // ← 角色站在哪
    m_pCharMakeDlg->ChangeComboStatus(0);                        // 默认"侠士"
    HELPERMGR->Init(); HELPERMGR->ShowRespect(1, FALSE);         // ← 左侧助手"香香"
    ...
    VECTOR3 v3Eye = { 16307.261719f, 30.643303f, 12567.238281f }; // ← 相机
    VECTOR3 v3Rotate = { -6.136824f, -6.966158f, 0.0f };
    m_pCharMakeCamera->InitCamera(g_pExecutive, &v3Eye, &v3Rotate, 0);
}
```

交互（`CCharMake::Process` / `cCharMakeManager`）：

| 行为 | 实现 |
| --- | --- |
| 右键拖（竖直） | 转相机 `m_pCharMakeCamera->RotateCamera` |
| 右键拖（水平） | 转角色 `m_fAngle -= dx * 0.01f * 30`（0.3°/像素） |
| 滚轮 | `ZoomInCamera` / `ZoomOutCamera` |
| 身高 / 体格 | 两条 0–100 滑条，每帧 `ApplyScale()`：`H = 0.9 + rate*0.2`，`W` 同理，`SetScale(W,H,W)` |
| 换性别 | 发型/脸/衣/鞋 全部归零，**销毁并重建角色对象** |
| 换武器 | 改的是**持械站姿动作**（`eMotion_Battle_Gum_Standard + i`），不是换模型 |
| 面板 | `$CHARMAKEDLG` 251×389，锚右下 `#OFFSET -15 90`；行序 名字/性别/头发/脸/(衣)/(鞋)/武器/身高/体格 |

**每个界面载哪张图**（`grep InitMap`，可复现：`py Saved/scratch/find_initmap.py`）：

| 界面 | 文件 | 地图 |
| --- | --- | --- |
| 标题/登录 | `MainTitle.cpp` | **94** |
| 创建角色 | `CharMake.cpp` | **103**（`//97` 注释） |
| 选角色 | `CharSelect.cpp` | **97**（`//103` 注释） |

`103 = 103_tiananlou`（`Docs/technical-spec.md:701`）。**结论：创建角色在 103 这张图里**，
而那间"客栈大堂"是 103 内部的一处房间（不是我上一轮以为的 97——97 是洞窟/泰坦王座，已实测）。

## 2. 那间屋子在 103 里的确切位置（离线量的，不靠试机位）

`Saved/scratch/obj_bboxes.py` 直接读 `Assets/Moxiang/ue_import/103_arch_*.obj` 的顶点，逐组算包围盒。
103 的几何分成**两个聚落**：

| 聚落 | 范围（OBJ 坐标） | 组成 |
| --- | --- | --- |
| **A：客栈/店铺区** | x **1000–4300**，y **1000–2600**，z 0–500 | `floor00`（1009–2531 × 1026–2545）、`floor01`（3332–4295 × 1641–2606）、`wall01/wall02`、`pillar02`（x 1712–3972）、`daco01`、**`wall_inn_04`**（1752–2187 × 2033–2320）、**`light00`（24042 顶点，x 1705–4297）** ← 灯与室内装饰 |
| B：天安楼（外景） | x 16400–21500，y 3600–6900，z 0–1900 | `house00`、`bukkung_01`、`wall00`、`pillar00/01`、`door00/01`、`store_02`、`54_nanju_water00` |

**导入到引擎后的坐标换算**（实测：OBJ `floor00` 中心 (1770, 1785, 240) → 引擎 actor 中心 (1770, **-1785**, 240)）：

```
engine = (obj.x, -obj.y, obj.z)
```

所以**客栈大堂在引擎坐标为 x 1000–4300、y −2600..−1000、z 0–500**，房间中心约 **(2650, −1800)**。
上一轮我在 (1770, −1785) 拍到的确实是这间屋子的一角（木构、柱子、柱上一盏灯笼），只是镜头顶在柱子上——
**不是找错了地方，是没按房间几何摆机位。**

## 3. 由此得到的摆法（下次开工直接照做，不再试）

1. 关卡只放 **A 聚落**（floor00/floor01/wall01/wall02/pillar02/daco01/wall_inn_04/light00 共 8 组），
   天安楼外景暂不放——创建界面用不到，也省一次导入；
2. 角色站 **(2000, −2750, 地面)**（2026-12-16 实测定稿；原建议的几何中心 (2650,−1800) 只看到天空/暗墙），
   站在 wall01 红窗墙前；朝向按固定机位与 CharacterYaw 0 保持面向镜头；
3. 相机在角色**前方 400–450 cm、高 180–220 cm**，`look_at` 角色头部；参考截图的构图是
   **人物居中偏左、右侧 1/4 留白给面板**；
4. 先截一张只带场景的图，与截图 4 对比；对上之后再叠 `$CHARMAKEDLG` 面板（第 1 节的坐标）。

## 4. 素材是否齐（避免再出现"白模"）

| 需要 | 现状 |
| --- | --- |
| A 聚落 8 组的贴图 | **齐**（`Saved/scratch/find_textures.py`：20/20 都有原图；`.tif` 直接导，`.dds` 用 `Tools/dds_to_png.py` 转） |
| 角色网格 | `SK_Man`（单网格，含 hair01/face01）；可换部件库已建好 17 个（`/Game/Moxiang/Skeletal/Creation`） |
| 面板底图/按钮 | 原作 UI 图集在 `ui/2D/1–12.png`（1024×1024 ×12），图集页归属未定位 ⚠️ |
| 顶部/底部装饰条 | `ui/2D/login_bar_bm_1024.png` / `login_bar_tm_1024.png` ✅ |

## 5. 上一轮为什么清掉

误删过一次：清理脚本用 `M_LZ_*` / `SM_LZ_*` 前缀，把**兰州图自己的建筑资产**也删了（232 个），
已用官方路径恢复：`bash Tools/uepy.sh Tools/rebuild_in_editor.py` → `REBUILD OK`，
`Tools/Status.ps1` = 307 actors + 默认视角，`Saved/level_manifest_lost.json` 不存在（无 LOST）。
**教训：清理按"本轮新建的确切资产名"删，不要按前缀。**
