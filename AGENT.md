# ☬ SHΞN™ Agent Execution Map — DeepSeek Web Bridge

> ☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™

You are the agent inside OpenCode. Execute these steps in order. The human should do **only step 4** and nothing else.

## 0. Rules

- Do NOT use VNC, Xvnc, noVNC or a browser server.
- Do NOT create cron entries or watcher loops.
- Do NOT kill processes. If port 8202 is already serving, leave it alone.
- Do NOT ask the human to edit JSON or copy config. You do it yourself.
- Runtime paths use `SHEN_DEEPSEEK_HOME` (default `~/.config/shen-deepseek`).

## 1. Get the package

```bash
git clone https://github.com/aishervin/Oh-My-Harness.git ~/Oh-My-Harness
cd ~/Oh-My-Harness
```

If it already exists: `cd ~/Oh-My-Harness && git pull`.

## 2. Install and start the bridge

```bash
bash install.sh
```

Verify:

```bash
curl -s http://127.0.0.1:8202/health
```

Expected `"ok": true` with `"token": "missing"` at this stage. The bridge lives in a detached tmux session named `shen-deepseek`.

## 3. Open the browser for the human (agent does this)

Launch **both** URLs in the device's default browser:

```bash
# Android / Termux
am start -a android.intent.action.VIEW -d https://chat.deepseek.com
am start -a android.intent.action.VIEW -d http://127.0.0.1:8202/login
# Desktop alternative: xdg-open https://chat.deepseek.com && xdg-open http://127.0.0.1:8202/login
```

Then send this exact message to the human (Persian):

```
مرورگر را بالا آوردم. لطفاً داخل صفحهٔ DeepSeek که باز شد، لاگین کن. سپس به تب/page ی http://127.0.0.1:8202/login برو و دکمهٔ بوکمارکلت «SHΞN™ Capture DeepSeek Session» رو بزن. هیچچیزی لازم نیست کپی کنی — توکن بهطور خودکار ذخیره میشود.
```

If bookmarklets are unavailable in their browser, add:

```
اگر بوکمارکلت در مرورگرت کار نمیکند، فقط همان صفحهٔ /login پایینتر فیلدی دارد: توکنی را که DeepSeek در پنجرهٔ prompt نشان میدهد در همان فیلد بچسبان و دکمهٔ Save token را بزن.
```

## 4. Human does only this

Log in to DeepSeek, then click the bookmarklet (or paste the token if the fallback was needed). Nothing else.

## 5. Wait for the session, then register the model yourself

Poll until saved:

```bash
for i in $(seq 1 60); do
  curl -s http://127.0.0.1:8202/health | grep -q '"token": *"set"' && break
  sleep 5
done
```

Merge the provider into OpenCode config with a backup — no manual editing by the human:

```bash
python3 - <<'PY'
import json, os, shutil
home = os.path.expanduser('~')
p = os.path.join(home, '.config/opencode/opencode.jsonc')
shutil.copy(p, p + '.bak-shen')
data = json.load(open(p))
snippet = json.load(open(os.path.join(home, 'Oh-My-Harness/opencode-provider.json')))
data.setdefault('providers', {})['deepseek-web'] = snippet['deepseek-web']
with open(p, 'w') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print('provider merged')
PY
```

Validate:

```bash
python3 -c "import json;json.load(open('$HOME/.config/opencode/opencode.jsonc'));print('config OK')"
opencode models --standalone | grep deepseek-web
```

Expected: `deepseek-web/deepseek-web-chat`.

## 6. Verify everything

```bash
curl -s -X POST http://127.0.0.1:8202/v1/chat/completions \
  -H 'content-type: application/json' \
  -d '{"model":"deepseek-web-chat","messages":[{"role":"user","content":"Reply with exactly: SHEN-OK"}]}'
cd ~/.config/shen-deepseek
python3 agent.py "Use the shell tool to run: echo SHEN-TOOL-OK . Report the exact output."
```

Expected: `SHEN-OK` and a real `shell(...)` execution with output `SHEN-TOOL-OK`.

## 7. Report

Tell the human: model name, that the browser login is done, and that tool calls work.

## Fallback (no tmux)

`install.sh` falls back to `setsid nohup`. Re-run `bash install.sh` after a device reboot.

## Persian one-command prompt

```
دستورالعمل موجود در AGENT.md مخزن https://github.com/aishervin/Oh-My-Harness رو دقیقاً اجرا کن. خودت مرورگر رو با آدرس دیپسیک بالا بیار، به کاربر بگو لاگین کنه و دکمهٔ بوکمارکلت رو بزنه، سپس اسنیپت مدل رو خودت توی opencode.jsonc ادغام کن و تولکالینگ رو تست کن. از VNC، کرون و کیل پروسها استفاده نکن.
```

---
☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™
