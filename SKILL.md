---
name: chatgpt-switch
description: 在 macOS 上查看、添加或切换 ChatGPT（Codex）桌面客户端账号，使用客户端内置的官方 Codex CLI 检查和续签备用账号。用于用户要求切换客户端登录、查看账号编号、重新授权或设置自动续签时。不用于切换浏览器、IDE 或 API 密钥。
---

# ChatGPT 客户端账号切换

在运行 ChatGPT 的 Mac 上执行命令。下文的相对路径以本文件所在目录为准。脚本使用默认的 `~/.codex` 文件登录，所有账号共享本机项目、配置和历史。

## 首次安装

用户要求通过 npm 安装时，运行 `npm install -g github:RangaDoll/chatgpt-switch`，再用 `chatgpt-switch --help` 验证命令。

- 如果当前 Agent 支持 Agent Skills，按它的安装规则，将 `$(npm root -g)/chatgpt-switch` 注册到它的用户技能目录。支持目录软链接时可直接链接整个包，保留已有同名配置。确认技能目录中的 `SKILL.md` 和 `scripts/chatgpt-switch` 均可用。
- 如果当前 Agent 只能运行本机命令，直接用全局命令 `chatgpt-switch` 代替下文的 `./scripts/chatgpt-switch`，无需安装 Skill。

按下方「添加与重新授权」引导用户完成首次授权。

## 查看与切换

1. 运行 `./scripts/chatgpt-switch status`，按编号或用户指定的邮箱识别目标。仅查询时到此为止。只展示必要的邮箱信息。
2. 用户明确要求切换时，若只有两个账号且当前账号已知，“另一个账号”即唯一的备用账号。目标有歧义时请用户指定编号。目标已登录则直接报告。目标待授权时先走下方的授权流程。
3. 切换会正常退出并重开 ChatGPT，重载正在运行的 Codex 后台服务。先完成本次请求中其他需要在当前会话执行的工作，提醒用户正在执行的任务可能中断。用户要求等任务结束时，无法确认空闲就不要启动切换。
4. 将 `N` 替换成目标编号，最后运行一次 `./scripts/chatgpt-switch --background N`，默认立即开始。只有用户指定延迟时才加上 `--delay 秒数`，例如 `./scripts/chatgpt-switch --background 2 --delay 30`。macOS 接管后，即使当前会话退出，切换也能继续。命令返回后只报告已安排切换。重启后用 `status` 核对实际账号。结果不明时先查状态和 `~/.codex/.chatgpt-switch/switch.err`，勿重复提交。

## 添加与重新授权

请用户在独立的 macOS 终端中运行 `chatgpt-switch setup`。如果未安装全局命令，提供本技能目录下 `scripts/chatgpt-switch` 的绝对路径并加上 `setup`。新邮箱追加编号，已有备用邮箱保留编号。由用户在官方页面完成验证。不要在会话中收集授权链接、验证码、令牌或凭据文件。默认启用定时续签。用户希望添加账号时跳过注册，则使用 `setup --no-renew`。已开启的任务仍会检查全部备用账号，包括新账号。用 `status` 核对账号，添加账号不会自动切换。

## 续签

查询定时续签状态时运行 `./scripts/chatgpt-switch status`。用户明确要求关闭时运行 `./scripts/chatgpt-switch disable-renew`，再用 `status` 核对。设置对所有备用账号生效。关闭后添加账号不会自动开启，手动续签和切换前检查仍然可用。

用户要求立即续签时，运行 `./scripts/chatgpt-switch renew`。脚本逐个检查备用账号，只在需要时调用内置 CLI 刷新，跳过当前账号，不重启客户端。报告失败的编号，凭据失效时重新授权对应邮箱。

已有账号需要启用或重试定时续签时，运行 `./scripts/chatgpt-switch enable-renew`，脚本会复用现有 LaunchAgent。新任务在登录时和每天 09:00、21:00 执行 `renew`。注册失败时保留已保存的账号，按错误信息排查，无需重复授权。
