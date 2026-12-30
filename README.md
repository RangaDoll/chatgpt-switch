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

这是非官方工具。所有账号共享本机项目、历史、配置和插件。凭据以明文保存在 `~/.codex/auth.json` 和 `~/.codex/.chatgpt-switch/`，请勿分享或同步。

<details>
<summary>启用 Codex Skill，用对话切换账号</summary>

```sh
skill="$HOME/.codex/skills/chatgpt-switch"
mkdir -p "$HOME/.codex/skills"
if [ ! -e "$skill" ] && [ ! -L "$skill" ]; then
  ln -s "$(npm root -g)/chatgpt-switch" "$skill"
fi
```

在 Codex 中说「切换到账号 2」。Skill 会通过 `--background` 交给 macOS 执行，客户端退出后切换仍会继续。

</details>

<details>
<summary>更新、卸载与旧版迁移</summary>

更新时重新执行 npm 安装命令。使用 nvm 或从手动安装迁移时，建议先在当前终端设置 `export npm_config_prefix="$HOME/.local"`，并确保 `~/.local/bin` 在 PATH 中。仅从手动安装迁移时需先备份并移走同名旧脚本。安装、更新、链接 Skill 和卸载时使用相同的 npm 目录。

以下命令关闭定时续签、移除指向此 npm 包的 Skill 链接并卸载命令，保留本机凭据。

```sh
chatgpt-switch disable-renew
skill="$HOME/.codex/skills/chatgpt-switch"
if [ -L "$skill" ] && [ "$(readlink "$skill")" = "$(npm root -g)/chatgpt-switch" ]; then
  unlink "$skill"
fi
npm uninstall -g chatgpt-switch
```

</details>

<details>
<summary>手动安装与常见问题</summary>

在仓库根目录执行以下命令，再运行 `chatgpt-switch setup`。

```sh
mkdir -p "$HOME/.local/bin"
install -m 700 scripts/chatgpt-switch "$HOME/.local/bin/chatgpt-switch"
export PATH="$HOME/.local/bin:$PATH"
```

- 找不到命令时，检查安装目录是否在 PATH 中。
- 备用账号授权失效时，重新运行 `setup` 并输入原邮箱，编号不变。
- 后台切换失败时，先查 `status`，再看 `~/.codex/.chatgpt-switch/switch.err`。

</details>
