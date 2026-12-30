# chatgpt-switch

在 macOS 上按编号切换 ChatGPT（Codex）桌面账号。支持多账号、自动续签和可选的 [Codex Skill](SKILL.md)。

**切换会重启客户端和运行中的 Codex 后台服务，可能中断任务。请先保存工作。**

## 快速开始

先在 `/Applications/ChatGPT.app` 登录账号 1，再打开独立终端。需要 Git、npm、`/usr/bin/python3` 和默认的 Codex 文件登录方式。

```sh
npm install -g github:RangaDoll/chatgpt-switch
chatgpt-switch setup
```

输入第二个邮箱，打开终端里的官方授权链接并完成登录。重复运行 `setup` 可添加更多账号。首次不想启用定时续签，可将第二行换成 `chatgpt-switch setup --no-renew`。

| 命令 | 用途 |
| --- | --- |
| `chatgpt-switch status` | 查看账号编号、当前账号和续签状态 |
| `chatgpt-switch 2` | 切换到账号 2，换成 `1` 即可切回 |
| `chatgpt-switch 2 --delay 30` | 30 秒后切换，不等待任务结束 |
| `chatgpt-switch renew` | 立即检查备用账号，按需续签 |
| `chatgpt-switch disable-renew` | 关闭定时续签，保留切换前检查 |
| `chatgpt-switch enable-renew` | 恢复定时续签 |

默认在登录 Mac 时和每天 **09:00、21:00** 检查备用账号，按需调用官方 Codex CLI 续签。关闭后再添加账号仍保持关闭。`--no-renew` 不会停用已有任务。

所有账号共享本机项目、历史、配置和插件。凭据以明文保存在 `~/.codex/auth.json` 和 `~/.codex/.chatgpt-switch/`，请勿分享或同步。

## 在 Agent 中使用

完成上面的安装和授权后，在终端运行一次，启用 Codex Skill。

```sh
mkdir -p "$HOME/.codex/skills"
skill="$HOME/.codex/skills/chatgpt-switch"
[ -e "$skill" ] || ln -s "$(npm root -g)/chatgpt-switch" "$skill"
```

在 Codex 对话中输入以下任意一句。

- `$chatgpt-switch 查看账号编号和续签状态`
- `$chatgpt-switch 切换到账号 2`
- `$chatgpt-switch 30 秒后切换到账号 1`

其他能执行本机命令的 Agent 可直接调用 `chatgpt-switch --background 2`。macOS 会在客户端退出后继续完成切换，当前 Agent 任务仍可能中断。
