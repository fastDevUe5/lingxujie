# 美术协作 · 首次资产交接与日常收发（croc）

适用：新加入的美术同事（macOS）和留在 Windows 侧的工程维护者。
**首次拿到工程**：`git clone` 之后，用 croc 收一次 git 里没有的二进制资产。之后日常是「谁改谁发，另一方收」。

> ⚠️ croc 只做**一次性传输**，不是版本控制。口令（code phrase）是一次性密钥——只在私聊里发，
> **不要写进仓库 / issue / 群公告**。

## 1. git 里有什么，没什么

| 来源 | 内容 | 怎么拿 |
| --- | --- | --- |
| git 仓库 | Tools / Docs / Source / Config / 部分小资产（约 48 MB） | `git clone git@github.com:fastDevUe5/lingxujie.git` |
| croc 首次交接包 | `Content/`（约 6.3 GB，UE 资产）、`Assets/`（约 1.6 GB，原始素材/导入中间件） | 第一次单独收（见 §3） |
| 不传 | `Saved/`、`Intermediate/`、`Binaries/`、`.git` | 编译/导入会重建 |

工程：`LingXuJie.uproject`，Unreal Engine **5.8.4**。

## 2. macOS 安装 croc

```bash
brew install croc
croc --version        # 期望 11.7.5 或更新（2026-12-27 时最新）
```

不想装命令行：浏览器打开 <https://getcroc.com> ，输入对方给的口令也能接收。

## 3. macOS 收（最常用）

在**工程根目录**（有 `LingXuJie.uproject` 的那层）打开终端（默认 zsh）：

```bash
CROC_SECRET='这里换成对方私聊给你的口令' croc
```

- macOS / Linux 建议用 `CROC_SECRET` 环境变量传口令，而不是 `croc <口令>` 命令行参数
  （避免口令出现在进程列表里）。也可以只敲 `croc`，让它提示输入口令（不进 shell 历史）。
- 对方用 `--zip` 发文件夹时，croc 会自动解压出 `Content/`、`Assets/`，直接落在当前目录。
- 同名文件会询问：`--overwrite` 直接覆盖，`--rename` 留旧文件另存新名；`--out <目录>` 指定落地目录。
- 收的时候**发送方必须在线**（它那边正拿同一条口令在等）。收完两边都会自动退出。

## 4. macOS 发（改了东西要给 Windows 这边）

```bash
cd <要发的文件夹的上级>
croc send --zip <文件夹名>
# 屏幕会打印:  Code is: xxxx-xxxx-xxxx
# 把这串口令私聊发给对方，然后保持终端开着等对方收
```

- 单文件 `croc send a.png`；多个文件 `croc send a.png b.png`。
- 想自己指定口令（可选）：`CROC_SECRET='自定口令' croc send --zip <文件夹>`（至少 6 个字符）。
- 想双人确认（防中间人）：任一方加 `--confirm`，两边核对屏幕上给出的两个词。
- 对方开始接收前别关终端；传完自动退出。

## 5. Windows 这边（收 / 发）

这台 Windows 的 croc 是 winget 装的 `schollz.croc 11.7.5`。
**这台机器实测必须带 `--internal-dns`**（Go 的 DNS 解析会超时，PowerShell 却通）：

```powershell
# 收（对方 macOS 发了口令）
croc --internal-dns <口令>

# 发（首次交接）
croc --internal-dns send --zip Content Assets
```

## 6. 首次交接（2026-12-27）

发送方：这台 Windows（croc 进程保持在线等对方来收）。包里的东西：

- `Content/`（约 6.3 GB）、`Assets/`（约 1.6 GB）
- `LXJ_repo_snapshot_20261227.zip`（git 跟踪文本的快照，约 28 MB；有 clone 权限就不需要它）
- `README_ART_TEAMMATE.txt`

步骤（macOS 新同事）：

```bash
git clone git@github.com:fastDevUe5/lingxujie.git LXJ
cd LXJ
CROC_SECRET='<对方私聊给你的口令>' croc
# 自动解压出 Content/ 和 Assets/ 之后：
ls Content | head        # 应该看到 Characters  Fab  ... 等目录
# 用 UE 5.8.4 打开 LingXuJie.uproject
```

- 2026-12-27 时点：`Content` 有 21911 个文件、`Assets` 有 50238 个（可做完整性抽查；工程在变，数字会更新）。
- 没有 GitHub 权限：用包里的 `LXJ_repo_snapshot_20261227.zip` 解压当起点。
- 口令**不在仓库里**，由发送方私聊单独给。失效了就找对方重开一次（Windows 侧：`croc --internal-dns send --zip Content Assets`）。

## 7. 常见问题

- **一直 connecting / timed out**：确认发送方还在等；Windows 侧加 `--internal-dns`；每次新起的 `croc send`
  口令都不同，要问对方当前这次的口令。
- **The code phrase is wrong**：口令打错或发送方已退出，重新要。
- **断线**：croc 支持断点续传，重新运行同一条命令即可。
- **口令泄露**：等于把这一次的文件交给任何人；让发送方 Ctrl+C 停掉并重新发。
- **长期协作**：需要版本历史 / 文件锁就用 Perforce P4（UE 标准，小团队免费）或 Syncthing；
  croc 只解决「传一次」。
- 仓库里其它文档提到的 `powershell ... Tools\\...` 都是 Windows 侧的；macOS 只看这份和根目录 `README.md` 即可。
