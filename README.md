# chatgpt-switch

Switch between ChatGPT (Codex) desktop accounts on macOS by number. Use the command line or an optional [Agent Skill](SKILL.md). The built-in Codex CLI refreshes saved credentials as needed.

**Save your work before switching.** The switch restarts ChatGPT and any running Codex background service, which can interrupt active tasks.

## Use with an agent

Send this prompt to an agent that can run commands on your Mac.

```text
Install https://github.com/RangaDoll/chatgpt-switch globally with npm.
If you support Agent Skills, follow SKILL.md in the repository to enable the skill.
Verify that the command works, then guide me through adding a second account.
```

Complete sign-in yourself in your browser. Here are a few requests you can try.

- List my ChatGPT accounts and show which one is active.
- Switch to account 2.
- Switch back to account 1 in 30 seconds.
- Help me add another account.
- Turn on automatic refresh.
- Turn off automatic refresh.

Agents without skill support can run `chatgpt-switch --background 2` directly.

## Use in Terminal

Sign in to your first account in `/Applications/ChatGPT.app`, then open a separate Terminal window. You need Git, npm, `/usr/bin/python3`, and the default file-based Codex login.

```sh
npm install -g github:RangaDoll/chatgpt-switch
chatgpt-switch setup
```

Enter your second email address and open the sign-in link printed in Terminal. Run `setup` again to add more accounts or reauthorize a saved account. To skip scheduled refresh on first setup, use `chatgpt-switch setup --no-renew`.

| Command | What it does |
| --- | --- |
| `chatgpt-switch status` | List accounts and show which one is active and whether scheduled refresh is enabled |
| `chatgpt-switch 2` | Switch to account 2. Use `1` to switch back |
| `chatgpt-switch 2 --delay 30` | Switch after 30 seconds, even if tasks are still running |
| `chatgpt-switch renew` | Check all inactive accounts and refresh credentials as needed |
| `chatgpt-switch disable-renew` | Disable scheduled refresh. Checks before switching still run |
| `chatgpt-switch enable-renew` | Enable scheduled refresh |

By default, macOS checks all inactive accounts at login and daily at **09:00 and 21:00**. Adding accounts preserves your refresh setting. `--no-renew` leaves an existing schedule in place.

All accounts share local projects, history, settings, and plugins. Credentials are stored in plain text in `~/.codex/auth.json` and `~/.codex/.chatgpt-switch/`. Do not share or sync these files.
