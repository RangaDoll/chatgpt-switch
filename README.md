# chatgpt-switch

在 macOS 上切换两个自己的 ChatGPT 账号。首次分别授权后，凭据有效期间可直接切换。两个账号共用本机 Codex 的项目、历史、配置和插件。

## 安装与使用

需要 `/Applications/ChatGPT.app`、应用内置的 Codex CLI、`/usr/bin/python3` 和默认文件登录方式。先在桌面端登录账号 1，再从仓库目录执行以下命令。

```sh
mkdir -p "$HOME/.local/bin"
install -m 700 chatgpt-switch "$HOME/.local/bin/chatgpt-switch"
export PATH="$HOME/.local/bin:$PATH"
chatgpt-switch setup
```

按提示输入另一个邮箱，在浏览器打开终端生成的链接，选择对应账号并完成验证。脚本核对邮箱后保存备用凭据，保留当前登录。授权链接仅供本次使用。

| 命令 | 作用 |
| --- | --- |
| `chatgpt-switch status` | 查看当前邮箱和账号编号 |
| `chatgpt-switch 1` 或 `chatgpt-switch 2` | 切换到指定账号 |
| `chatgpt-switch renew` | 检查备用账号，按需续签 |
| `chatgpt-switch setup` | 添加或重新授权备用账号 |

**切换前先保存工作。** 脚本会退出并重开 ChatGPT，重载正在运行的 Codex 后台服务，可能中断任务。切换后请在桌面端核对账号。

## 可选的自动续签

在仓库目录执行一次，启用登录时和每天 09:00、21:00 的检查。已有定时任务可跳过。

```sh
mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
agent="$HOME/Library/LaunchAgents/local.chatgpt-switch-renew.plist"
sed "s|__HOME__|$HOME|g" renew.plist.in > "$agent"
launchctl bootstrap "gui/$(id -u)" "$agent"
```

备用访问令牌剩余不超过 48 小时，或距上次刷新至少 5 天时，脚本通过 Codex CLI 续签，无需调用模型。切换前也会检查。续签失败会请求系统通知，凭据失效时需重新授权。

## 凭据安全

这是非官方工具。当前凭据和备用凭据分别以明文保存在 `~/.codex/auth.json` 和 `~/.codex/.chatgpt-switch/other.json`，仅当前用户可读写。请勿上传、分享或用其他工具同时刷新这些凭据。

运行 `/usr/bin/python3 -B test_switch.py` 可用模拟账号测试。
