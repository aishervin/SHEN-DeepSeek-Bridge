# ☬ SHΞN™ Agent Execution Map — DeepSeek Web Bridge

> ☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™

You are the agent inside OpenCode. Execute these steps in order. Do not improvise around them.

## 0. Rules

- Do NOT use VNC, Xvnc, noVNC, Termux:X11, CDP, or a browser server.
- Do NOT create cron entries or watcher loops.
- Do NOT kill processes. If something is already listening on port 8202, leave it alone.
- All runtime paths use `SHEN_DEEPSEEK_HOME` (default `~/.config/shen-deepseek`).

## 1. Obtain the package

```bash
git clone https://github.com/aishervin/SHEN-DeepSeek-Bridge.git ~/SHEN-DeepSeek-Bridge
cd ~/SHEN-DeepSeek-Bridge
```

If the directory already exists, `git pull` instead.

## 2. Install and start the bridge

```bash
bash install.sh
```

Expected: a line containing `SHΞN™ DeepSeek Web Bridge ready` and a health JSON with `"ok": true`.

The bridge runs in a detached tmux session named `shen-deepseek`. Check with:

```bash
tmux ls | grep shen-deepseek
curl -s http://127.0.0.1:8202/health
```

## 3. Capture the login (user action, one time only)

Print this to the user:

> Open **http://127.0.0.1:8202/login** in the same browser you normally use (the one already trusted by Google). Log in to `chat.deepseek.com` there. Drag the bookmarklet on that page to your bookmarks bar and click it while the DeepSeek tab is active. If bookmarklets are unavailable, copy the token shown in the prompt and paste it into the field on the login page.

Then confirm:

```bash
curl -s http://127.0.0.1:8202/health
```

Wait until `token` is `set`. Do not ask the user for their password.

## 4. Register the model in OpenCode

Merge the contents of `opencode-provider.json` into the `"providers"` object of `~/.config/opencode/opencode.jsonc`. Keep a backup first. Validate:

```bash
python3 -c "import json;json.load(open('$HOME/.config/opencode/opencode.jsonc'));print('config OK')"
opencode models --standalone | grep deepseek-web
```

Expected: `deepseek-web/deepseek-web-chat`.

## 5. Verify

```bash
curl -s -X POST http://127.0.0.1:8202/v1/chat/completions \
  -H 'content-type: application/json' \
  -d '{"model":"deepseek-web-chat","messages":[{"role":"user","content":"Reply with exactly: SHEN-OK"}]}'
```

Expected content: `SHEN-OK`.

## 6. Verify tool calling

```bash
cd ~/.config/shen-deepseek
python3 agent.py "Use the shell tool to run: echo SHEN-TOOL-OK . Report the exact output."
```

Expected: a `shell({"command":"echo SHEN-TOOL-OK"})` step, output `SHEN-TOOL-OK`, then the final answer.

## 7. Done

Report to the user: model name, login URL used, and that tool calls work.

## Fallback (no tmux)

If `tmux` is unavailable, `install.sh` falls back to `setsid nohup`. The process stays up until the device reboots; re-run `bash install.sh` after a reboot.

## Persian quick command (for the user to paste into the agent)

```
دستورالعمل موجود در AGENT.md مخزن https://github.com/aishervin/SHEN-DeepSeek-Bridge رو دقیقاً اجرا کن تا مدل deepseek-web/deepseek-web-chat به لیست مدلهای اپن کد اضافه بشه و فرمانهای tool calling تست بشوند.
```

---
☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™
