# ChatGPT 账号切换 · Codex Skill

在 macOS 上通过对话切换 ChatGPT（Codex）桌面客户端账号。每个邮箱首次授权一次，按添加顺序编号，数量不限。切换时脚本核对目标账号，正常退出并重开客户端，重载运行中的 Codex 后台服务。备用账号由客户端内置的官方 Codex CLI 按需续签。

**切换可能中断正在执行的任务。** 建议等其他任务结束后再切换。Skill 默认立即启动 macOS 的一次性任务，让切换脚本在客户端退出后继续运行。如需延迟，可说“30 秒后切换到账号 2”或运行 `chatgpt-switch 2 --delay 30`。延迟不会检测任务是否结束。

## 安装 Skill

适用于 `/Applications/ChatGPT.app`、其内置 Codex CLI、`/usr/bin/python3` 和默认的 `~/.codex` 文件登录方式。仓库根目录就是 [Skill](SKILL.md)。在仓库根目录执行以下命令，将 Skill 安装到用户目录，并把同名终端命令指向它。

```sh
skill="$HOME/.codex/skills/chatgpt-switch"
mkdir -p "$skill" "$HOME/.local/bin"
cp -R SKILL.md README.md agents scripts assets "$skill/"
chmod 700 "$skill/scripts/chatgpt-switch"
ln -sfn "$skill/scripts/chatgpt-switch" "$HOME/.local/bin/chatgpt-switch"
export PATH="$HOME/.local/bin:$PATH"
chatgpt-switch status
```

首次使用时，先在客户端登录账号 1，再在独立终端运行 `chatgpt-switch setup`，按提示完成官方授权。每次输入新邮箱就添加一个账号，输入已有备用邮箱会更新其授权。旧版双账号用户保留原编号，首次配置、续签或切换时自动迁移备用凭据。

## 在 Codex 中使用

- `$chatgpt-switch 查看当前账号和所有编号`
- `$chatgpt-switch 切换到账号 3`
- `$chatgpt-switch 检查并续签所有备用账号`

切换后用 `chatgpt-switch status` 查看 Codex 当前账号，并在客户端头像菜单核对。后台切换失败时查看 `~/.codex/.chatgpt-switch/switch.err`。从独立终端运行 `chatgpt-switch 3` 会立即开始切换。

## 自动续签

切换前会检查目标账号。要在登录时和每天 09:00、21:00 自动检查所有备用账号，可在安装后执行一次以下命令。已配置旧版续签任务的用户可直接沿用，不要重复安装。

```sh
mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
agent="$HOME/Library/LaunchAgents/local.chatgpt-switch-renew.plist"
sed "s|__HOME__|$HOME|g" "$HOME/.codex/skills/chatgpt-switch/assets/renew.plist.in" > "$agent"
launchctl bootstrap "gui/$(id -u)" "$agent"
```

访问令牌剩余不超过 48 小时，或距上次刷新至少 5 天时，脚本在隔离的临时目录中调用官方 CLI。也可用 `chatgpt-switch renew` 手动触发检查。续签不会重启客户端，单个账号失败不影响其他账号。授权失效时用 `setup` 重新授权该邮箱。

## 数据与测试

这是非官方切换工具。账号共享本机 Codex 项目、历史、插件和配置。凭据以明文保存在仅当前用户可读写的 `~/.codex/auth.json` 和 `~/.codex/.chatgpt-switch/account-N.json`。请勿上传、同步或分享这些文件。

在仓库根目录运行 `/usr/bin/python3 -B tests/test_switch.py`，使用临时文件和模拟账号测试。
