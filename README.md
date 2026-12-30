# chatgpt-switch

在 Mac 上用 `chatgpt-switch 2` 切换到第 2 个 ChatGPT（Codex）账号。脚本会检查目标账号、重启桌面客户端，并在重启后通过官方 Codex CLI 核对登录结果。

每个邮箱首次授权一次，账号数量不限。平时可以直接在终端按编号切换，也可以安装 [Codex Skill](#用对话切换账号)，说「切换到账号 2」。备用账号支持[定时续签](#管理自动续签)。

> [!IMPORTANT]
> 切换会退出并重开 ChatGPT，同时重载正在运行的 Codex 后台服务。**请先保存工作，等进行中的任务结束。** 所有账号共用本机 Codex 项目、历史、配置和插件。

## 第一次使用

### 1. 用 npm 安装

先在 Mac 上的 `/Applications/ChatGPT.app` 登录第一个账号。请确认已安装 Git、Node.js 和 npm，并且 `/usr/bin/python3` 可用。脚本使用客户端内置的 Codex CLI 和默认的 `~/.codex` 文件登录方式。

> [!TIP]
> 使用 nvm 或已手动安装旧版的用户，请先看[固定安装路径与旧版迁移](#固定安装路径与旧版迁移)。如果不使用 npm，也可以[只安装 Python 脚本](#只安装-python-脚本)。

在独立的 macOS 终端里运行以下命令。npm 会直接从 GitHub 获取脚本和可选的 Skill，无需手动克隆仓库。

```sh
npm install -g github:RangaDoll/chatgpt-switch
chatgpt-switch status
```

如果已经下载源码，可在仓库根目录用 `npm install -g --install-links .` 代替上面的 GitHub 安装命令。

确认显示的是当前登录邮箱。首次使用时看到「尚未设置备用账号」是正常的。安装本身不会添加账号、注册定时任务或启用 Skill。

### 2. 添加第二个账号

在独立终端中运行以下命令，默认开启定时续签。首次添加时如果不希望创建后台任务，请改用 `chatgpt-switch setup --no-renew`。

```sh
chatgpt-switch setup
```

1. 输入第二个账号的邮箱。直接回车可取消。
2. 在浏览器打开终端显示的官方授权链接，选择刚才输入的邮箱并完成验证。如果没看到目标邮箱，选择「使用其他账号」。
3. 等终端提示账号已保存，再运行 `chatgpt-switch status` 查看编号。添加账号不会切换当前登录。

例如，按默认设置添加成功后会看到类似输出。

```text
当前 Codex 账号 alice@example.com
账号 1  alice@example.com （当前）
账号 2  bob@example.com
定时续签：已开启
```

要添加第 3 个或更多账号，重复运行 `chatgpt-switch setup`。新邮箱按顺序追加编号。输入已有备用邮箱会更新该账号的授权，原编号不变。

### 3. 切换账号

保存工作后，在终端运行以下命令。

```sh
chatgpt-switch 2
```

脚本默认立即开始，先比对本机保存的邮箱，必要时续签，再重启客户端。重启后请在 ChatGPT 头像菜单核对邮箱。需要切回第一个账号时，运行 `chatgpt-switch 1`。

## 命令速查

| 想做什么 | 在终端运行 |
| --- | --- |
| 查看账号编号、当前账号和定时续签状态 | `chatgpt-switch status` 或 `chatgpt-switch` |
| 添加账号或重新授权备用邮箱 | `chatgpt-switch setup` |
| 添加账号并跳过定时任务注册 | `chatgpt-switch setup --no-renew` |
| 立即切换到账号 2 | `chatgpt-switch 2` |
| 30 秒后切换到账号 2 | `chatgpt-switch 2 --delay 30` |
| 让 macOS 在后台执行切换 | `chatgpt-switch --background 2` |
| 立即检查全部备用账号，按需续签 | `chatgpt-switch renew` |
| 开启或恢复定时续签 | `chatgpt-switch enable-renew` |
| 关闭定时续签，保留账号和时间表 | `chatgpt-switch disable-renew` |

延迟切换由 macOS 在后台执行。倒计时结束就会开始切换，不会等待其他任务完成。看到「已安排」后，请等客户端重开再核对结果。

## 管理自动续签

首次按默认方式完成 `setup` 后，脚本会注册当前 macOS 用户的 LaunchAgent，在登录系统时和每天 **09:00、21:00** 检查全部备用账号。无需保持终端或 ChatGPT 打开。续签跳过当前账号，不会重启客户端。

- **首次不想开启**，用 `setup --no-renew`。以后添加账号仍保持关闭，直到运行 `enable-renew`。
- **已经开启，想要关闭**，用 `disable-renew`。定时续签对所有备用账号生效。已有任务时，`setup --no-renew` 会保留该任务，新账号也会被检查。
- **只想手动检查**，关闭定时续签后运行 `renew`。切换前仍会检查目标账号。

访问令牌剩余有效期不超过 48 小时，或距上次刷新至少 5 天时，脚本会在隔离的临时目录中调用官方 Codex CLI 续签。某个账号失败不会阻止检查其他账号。

## 用对话切换账号

命令行可独立使用。想通过 Codex 对话操作时，执行以下命令，将 npm 包中附带的 [Skill](SKILL.md) 链接到 Codex。请使用安装时的 npm 环境。

```sh
skill="$HOME/.codex/skills/chatgpt-switch"
mkdir -p "$HOME/.codex/skills"
if [ ! -e "$skill" ] && [ ! -L "$skill" ]; then
  ln -s "$(npm root -g)/chatgpt-switch" "$skill"
fi
```

如果已有同名 Skill 目录，请保留原目录，无需重复创建链接。安装后可以说「查看所有 ChatGPT 账号」「切换到账号 3」或「30 秒后切换到账号 2」。Skill 将切换交给 macOS 独立执行。首次授权仍需在独立终端和浏览器中完成。

## 更新与卸载

**更新**时重新运行 GitHub 安装命令，再检查账号和续签状态。请使用与首次安装相同的 npm 全局目录，避免定时任务和 Skill 指向旧版本。

```sh
npm install -g github:RangaDoll/chatgpt-switch
chatgpt-switch status
```

**卸载**前先关闭已开启的定时续签。若从未开启，可跳过第一行。如果用上面的命令安装了 Skill，一并移除指向该 npm 包的链接。以下操作保留本机账号、授权凭据和原有的独立 Skill 目录。

```sh
chatgpt-switch disable-renew
skill="$HOME/.codex/skills/chatgpt-switch"
if [ -L "$skill" ] && [ "$(readlink "$skill")" = "$(npm root -g)/chatgpt-switch" ]; then
  unlink "$skill"
fi
npm uninstall -g chatgpt-switch
```

重新安装后，如需恢复定时续签，运行 `chatgpt-switch enable-renew`。

## 其他安装方式

### 固定安装路径与旧版迁移

如果此前手动安装过独立脚本，请先用 `ls -l "$HOME/.local/bin/chatgpt-switch"` 确认它是旧脚本。安装前将旧脚本移到其他位置备份，避免与 npm 创建的同名命令冲突。

从独立脚本迁移时，请把 npm 安装目录固定为 `~/.local`，让原有 Skill 和续签任务继续使用同一入口。使用 nvm 时也推荐这样安装，避免切换 Node.js 版本影响命令路径。在当前终端中先设置以下两个环境变量，随后按上文安装。更新、安装 Skill 或卸载时使用相同设置。仅在当前终端设置 `npm_config_prefix`，避免改变其他项目的安装目录。

```sh
export npm_config_prefix="$HOME/.local"
export PATH="$HOME/.local/bin:$PATH"
```

安装后用 `command -v chatgpt-switch` 确认入口为 `$HOME/.local/bin/chatgpt-switch`。如果新终端找不到命令，只需把上面的 `export PATH` 一行加入 `~/.zshrc`。原有账号和编号保留，旧版双账号凭据会在首次配置、续签或切换时自动迁移。

### 只安装 Python 脚本

如果不使用 npm，可下载源码，在仓库根目录运行以下命令。两种安装方式任选其一。新开终端找不到命令时，将 `export PATH` 那一行加入 `~/.zshrc`。

```sh
mkdir -p "$HOME/.local/bin"
install -m 700 scripts/chatgpt-switch "$HOME/.local/bin/chatgpt-switch"
export PATH="$HOME/.local/bin:$PATH"
chatgpt-switch status
```

如需配合 Skill 使用，在仓库根目录运行以下命令。

```sh
skill="$HOME/.codex/skills/chatgpt-switch"
mkdir -p "$skill/scripts"
cp -R SKILL.md agents "$skill/"
ln -sfn "$HOME/.local/bin/chatgpt-switch" "$skill/scripts/chatgpt-switch"
```

## 常见问题

- **npm 安装后找不到命令时**，用 `npm prefix -g` 查看全局目录，确认该目录下的 `bin` 已加入 `PATH`。如果安装过多个版本，用 `type -a chatgpt-switch` 检查当前命令的来源。
- **显示待授权或邮箱不符时**，重新运行 `chatgpt-switch setup`，输入对应的备用邮箱，使用新链接选择同一个邮箱。
- **账号已保存但定时任务未加载时**，运行 `chatgpt-switch enable-renew`，再用 `chatgpt-switch status` 检查，无需重新授权。
- **后台切换没有完成时**，先用 `chatgpt-switch status` 查看本机保存的当前账号，再检查 `~/.codex/.chatgpt-switch/switch.err`，避免重复切换。

## 本地数据与测试

这是非官方工具。当前账号凭据保存在 `~/.codex/auth.json`，备用凭据保存在 `~/.codex/.chatgpt-switch/account-N.json`。凭据为明文文件，仅当前用户可读写。请勿上传、同步或分享凭据及授权链接。

开发者可在仓库根目录运行 `npm test` 或 `/usr/bin/python3 -B tests/test_switch.py`，使用模拟账号测试。
