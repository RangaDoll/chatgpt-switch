# chatgpt-switch

在 macOS 上按编号切换 ChatGPT（Codex）桌面账号。支持多账号、自动续签和可选的 [Agent Skill](SKILL.md)。

**切换会重启客户端和运行中的 Codex 后台服务，可能中断任务。请先保存工作。**

## 在 Agent 中使用

**首次安装**，把下面这段话复制给能在 Mac 上执行命令的 Agent。

```text
请用 npm 全局安装 https://github.com/RangaDoll/chatgpt-switch
如果你支持 Agent Skills，请按仓库里的 SKILL.md 为自己启用这个技能。
确认命令可用后，引导我添加第二个账号。
```

首次授权需你本人在浏览器中完成。之后可以这样向 Agent 提出请求。

- 查看我有哪些 ChatGPT 账号
- 切换到账号 2
- 30 秒后切换到账号 1
- 帮我添加一个新账号
- 开启自动续签
- 关闭自动续签

不支持 Skill 的 Agent 也可以直接运行本机命令，例如 `chatgpt-switch --background 2`。

## 在终端中使用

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
