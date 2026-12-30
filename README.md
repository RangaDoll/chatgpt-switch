# chatgpt-switch

在 macOS 上按编号切换 ChatGPT（Codex）桌面客户端账号。只需安装一个命令行脚本，首次添加备用账号后自动启用定时续签。需要通过对话操作时，可另装 [Codex Skill](SKILL.md)。

**切换前请保存工作。** 脚本会核对目标账号，正常退出并重开 ChatGPT，重载运行中的 Codex 后台服务。正在执行的任务可能中断。

## 安装命令行脚本

需要 `/Applications/ChatGPT.app`、客户端内置的官方 Codex CLI、`/usr/bin/python3` 和默认的 `~/.codex` 文件登录方式。在仓库根目录执行以下命令，安装后可独立使用，无需保留仓库。

```sh
mkdir -p "$HOME/.local/bin"
install -m 700 scripts/chatgpt-switch "$HOME/.local/bin/chatgpt-switch"
export PATH="$HOME/.local/bin:$PATH"
chatgpt-switch status
```

如果新终端找不到命令，将上面的 `export PATH` 一行加入 `~/.zshrc`。

先在桌面端登录账号 1，再在独立终端运行 `chatgpt-switch setup`。输入备用邮箱，在浏览器打开终端给出的官方授权链接，选择对应账号并完成验证。脚本会核对邮箱、保存凭据并启用自动续签，当前账号保持登录。

## 日常使用

| 命令 | 作用 |
| --- | --- |
| `chatgpt-switch setup` | 输入新邮箱追加账号，输入已有备用邮箱更新授权，编号不变 |
| `chatgpt-switch status` | 查看账号编号、当前账号和待授权账号 |
| `chatgpt-switch 2` | 立即切换到账号 2，可换成任意已授权编号 |
| `chatgpt-switch 2 --delay 30` | 由 macOS 在 30 秒后开始切换，不检测任务是否结束 |
| `chatgpt-switch renew` | 立即检查所有备用账号，按需续签 |
| `chatgpt-switch enable-renew` | 已有账号时启用或重试定时续签，无需重新登录 |

旧版双账号用户保留原编号，首次配置、续签或切换时自动迁移备用凭据。切换后可用 `status` 查看 Codex 当前账号，并在客户端头像菜单核对。后台切换失败时查看 `~/.codex/.chatgpt-switch/switch.err`。

## 自动续签

`setup` 成功后，脚本自动注册当前 macOS 用户的 LaunchAgent，登录时和每天 09:00、21:00 检查所有备用账号。已配置的续签任务会沿用。无需保持终端或客户端打开。请保留已安装的脚本路径。

访问令牌剩余不超过 48 小时，或距上次刷新至少 5 天时，脚本在隔离的临时目录中调用官方 CLI 续签。切换前也会检查目标账号。续签跳过当前账号，不重启客户端，单个账号失败不影响其他账号。授权失效时用 `setup` 重新授权该邮箱。

## 可选安装 Codex Skill

安装命令行脚本后，在仓库根目录执行下列命令。Skill 和定时任务共用同一份命令行脚本，移除 Skill 不影响终端或自动续签。

```sh
skill="$HOME/.codex/skills/chatgpt-switch"
mkdir -p "$skill/scripts"
cp -R SKILL.md agents "$skill/"
ln -sfn "$HOME/.local/bin/chatgpt-switch" "$skill/scripts/chatgpt-switch"
```

在 Codex 中可以说「查看所有 ChatGPT 账号」「切换到账号 3」或「30 秒后切换到账号 2」。Skill 把切换交给 macOS 独立执行，默认立即开始。

## 数据与测试

这是非官方切换工具。所有账号共享本机 Codex 项目、历史、配置和插件。凭据以明文保存在仅当前用户可读写的 `~/.codex/auth.json` 和 `~/.codex/.chatgpt-switch/account-N.json`。请勿上传、同步或分享这些文件。

在仓库根目录运行 `/usr/bin/python3 -B tests/test_switch.py`，使用临时文件和模拟账号测试。
