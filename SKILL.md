---
name: chatgpt-switch
description: List, add, reauthorize, or switch ChatGPT (Codex) desktop accounts on macOS. Use for account numbers, the active desktop login, and manual or scheduled credential refresh through the built-in Codex CLI. Browser profiles, IDE accounts, and API keys are outside the scope of this skill.
---

# Switch ChatGPT desktop accounts

Run commands on the Mac that runs ChatGPT. Resolve relative paths from the directory containing this file. The script uses the default file-based login in `~/.codex`. All accounts share local projects, settings, and history.

## First-time installation

When the user asks for an npm installation, run `npm install -g github:RangaDoll/chatgpt-switch` and verify it with `chatgpt-switch --help`.

- For agents that support Agent Skills, register `$(npm root -g)/chatgpt-switch` in the agent's user skills directory using its installation conventions. If directory symlinks are supported, link the whole package. Preserve any existing skill with the same name. Verify that `SKILL.md` and `scripts/chatgpt-switch` are accessible.
- For agents with shell access only, substitute the global `chatgpt-switch` command for `./scripts/chatgpt-switch` below.

Guide the user through [adding an account](#add-or-reauthorize-an-account).

## Check or switch accounts

1. Run `./scripts/chatgpt-switch status`. Identify the target by number or the email the user provided. For a status request, stop here and show only the email information needed.
2. Switch only on an explicit request. With two accounts and a known active account, "the other account" identifies the inactive one. If the target is ambiguous, ask for its number. If it is already active, report that. If it needs authorization, complete the sign-in flow below first.
3. Finish any other requested work that depends on the current session. Warn the user that restarting ChatGPT and the running Codex service may interrupt active tasks. If the user asked to wait for tasks to finish and you cannot confirm they are idle, do not start the switch.
4. As the last step, run `./scripts/chatgpt-switch --background N` once, replacing `N` with the target number. The switch starts immediately unless the user requests a delay, for example `./scripts/chatgpt-switch --background 2 --delay 30`. macOS runs the switch independently of the current session.
5. Report only that the switch was scheduled until you can verify it with `status` after restart. If the result is unclear, check `status` and `~/.codex/.chatgpt-switch/switch.err` before retrying.

## Add or reauthorize an account

Ask the user to run `chatgpt-switch setup` in a separate macOS Terminal window. If the global command is unavailable, give the absolute path to this skill's `scripts/chatgpt-switch` followed by `setup`. New addresses get the next number. Reauthorizing an inactive account preserves its number.

The user completes sign-in on the official page. Never ask for sign-in links, verification codes, tokens, or credential files in chat. Verify the result with `status`. Setup leaves the current account active.

Scheduled refresh defaults to on. Use `setup --no-renew` when the user wants to skip registration. An existing schedule still covers every inactive account, including newly added accounts.

## Refresh credentials

- Check scheduled refresh with `./scripts/chatgpt-switch status`. On an explicit request to disable it, run `./scripts/chatgpt-switch disable-renew` and verify with `status`. The setting applies to all inactive accounts and persists across setup. Manual refresh and checks before switching remain available.
- To check now, run `./scripts/chatgpt-switch renew`. The built-in CLI refreshes inactive accounts as needed without restarting ChatGPT. Report failed account numbers and guide the user through reauthorization if necessary.
- To enable or retry scheduled refresh, run `./scripts/chatgpt-switch enable-renew`. The script reuses the existing LaunchAgent. A new schedule runs at login and daily at 09:00 and 21:00. If registration fails, keep the saved accounts and troubleshoot the error. Registration alone does not require signing in again.
