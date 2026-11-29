# ☬ SHΞN™ DeepSeek Web Bridge

> ☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™
> Trademark notice: SHΞN™ and SHΞЯVIN™ are trademarks of the author. All other marks belong to their owners.

Connect the **free DeepSeek web chat** to OpenCode — no API key, no paid tier, no VNC, no browser server on the phone. The web session is captured once from the user's own trusted browser, then a single Python process keeps talking to DeepSeek in the background and exposes a clean OpenAI-compatible API.

## Why

DeepSeek through the official API is paid. Through `chat.deepseek.com` with a logged-in account it is free and effectively unlimited. This bridge:

- uses the real web session (Bearer token + cookies from `localStorage`),
- solves DeepSeek's `DeepSeekHashV1` proof-of-work locally (~1–2 s per request),
- translates plain-text tool blocks into OpenAI `tool_calls`, so OpenCode agents work normally,
- keeps the model catalog entry `deepseek-web/deepseek-web-chat` in OpenCode's model list.

## Layout

```
SHEN-DeepSeek-Bridge/
├── install.sh                 # one-shot installer + tmux starter
├── skill.md                   # persistent agent skill, injected every message
├── opencode-provider.json     # provider snippet for opencode.jsonc
├── AGENT.md                   # execution map for the OpenCode internal agent
├── docs/PROMPT-fa.md          # Persian one-command prompt for the user
├── py/
│   ├── bridge.py              # OpenAI-compatible server + /login + /import
│   ├── deepseek.py            # web API client (session, PoW, SSE)
│   ├── protocol.py            # DeepSeek text <-> OpenAI tool_calls
│   ├── pow.py                 # PoW orchestration
│   ├── pow_fast.c             # tiny compiled Keccak kernel
│   └── agent.py               # standalone terminal agent (local tools)
└── README.md
```

## Install (user)

```bash
git clone https://github.com/aishervin/SHEN-DeepSeek-Bridge.git
cd SHEN-DeepSeek-Bridge
bash install.sh
```

Then open **http://127.0.0.1:8202/login** in the browser that is already trusted by Google, log in to DeepSeek there, click the bookmarklet once. The token is saved to `~/.config/shen-deepseek/session.json` (mode 600).

## Install (agent inside OpenCode)

Give the agent this single instruction — it performs every step, including opening the browser and merging the config:

```
Read AGENT.md at the root of https://github.com/aishervin/SHEN-DeepSeek-Bridge and execute it exactly.
```

`AGENT.md` contains the full map: install, login relay, OpenCode config merge, verification. A Persian version is in `docs/PROMPT-fa.md`.

## OpenCode model

After install, add `opencode-provider.json` into the `providers` object of `~/.config/opencode/opencode.jsonc`, or let the agent do it. The model appears as:

```
deepseek-web/deepseek-web-chat
```

## Tool calling

The free web chat has no native function calling. This package injects `skill.md` into every message, teaching the model to emit:

```
<tool_call>
{"name":"shell","arguments":{"command":"pwd"}}
</tool_call>
```

`protocol.py` parses one or many such blocks (also DeepSeek's native DSML format), validates names/arguments against the advertised schemas, and emits OpenAI `tool_calls`. Invalid blocks return `[system]: invalid tool_call: ...` so the model self-corrects. Tool results are fed back as `[tool result: <name>] ...`.

## Standalone agent

```bash
cd ~/.config/shen-deepseek
python3 agent.py "Use the shell tool to run pwd and report the exact output"
```

## Notes

- `session.json` expires eventually. Re-run the bookmarklet to refresh; no password typing inside a terminal browser is ever needed.
- All runtime files live under `SHEN_DEEPSEEK_HOME` (default `~/.config/shen-deepseek`).
- No cron jobs, no VNC, no X server, no persistent watcher loops are required. The bridge runs inside a detached `tmux` session named `shen-deepseek`.

---
☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™
