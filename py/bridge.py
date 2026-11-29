#!/usr/bin/env python3
# ☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™
# Trademark notice: SHΞN™ and SHΞЯVIN™ are trademarks of the author.
"""OpenAI-compatible bridge backed by the free DeepSeek web session.
Pure Python (stdlib) + compiled PoW kernel. No browser, no API key.
Run: python3 bridge.py [port]   (default 8202)
"""
from __future__ import annotations

import json
import os
import sys
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from deepseek import Session
from protocol import messages_to_prompt, parse_tool_output, format_invalid_call

ROOT = Path(os.environ.get("SHEN_DEEPSEEK_HOME", str(Path.home() / ".config/shen-deepseek")))
ROOT.mkdir(parents=True, exist_ok=True)
SESSION_FILE = ROOT / "session.json"
if not SESSION_FILE.exists():
    SESSION_FILE.write_text('{"authorization":"","cookies":[],"headers":{}}')
MODEL = "deepseek-web-chat"
SESSION = Session()

LOGIN_HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SHΞN™ DeepSeek Login Relay</title>
<style>body{font:15px system-ui;max-width:760px;margin:2rem auto;padding:0 1rem;color:#111}
code,pre{background:#f2f4f8;padding:.5rem;border-radius:6px;overflow:auto}
button{background:#4d6bff;color:#fff;border:0;border-radius:8px;padding:.7rem 1.2rem;font-weight:600}
input{width:100%;padding:.7rem;box-sizing:border-box;border:1px solid #ccc;border-radius:6px}
.ok{color:#0a7a2f;font-weight:700}.warn{color:#b00020}</style></head><body>
<h1>☬ SHΞN™ DeepSeek Login Relay</h1>
<p>Connect the free DeepSeek <em>web</em> account to OpenCode — no API key.</p>
<ol>
<li>Open <a href="https://chat.deepseek.com" target="_blank" rel="noopener">chat.deepseek.com</a> in this same browser and log in normally.</li>
<li>Drag this bookmarklet to your bookmarks bar, then click it while the DeepSeek tab is active:
<pre><a href="javascript:(()=>{var t='';try{t=JSON.parse(localStorage.getItem('userToken')||'{}').value||''}catch(e){}var c=document.cookie||'';var u=navigator.userAgent;fetch('http://127.0.0.1:8202/import',{method:'POST',mode:'no-cors',headers:{'content-type':'text/plain'},body:JSON.stringify({token:t,cookie:c,ua:u})});prompt('SHΞN™ — token copied:',t)})()">SHΞN™ Capture DeepSeek Session</a></pre></li>
<li>Come back here — you should see <span class="ok">CONNECTED</span>.</li>
</ol>
<p>Mobile fallback: if bookmarklets are unavailable, copy the token shown by the prompt and paste it below.</p>
<input id="tok" placeholder="Paste DeepSeek user token">
<button onclick="post()">Save token</button>
<p id="msg"></p>
<script>
async function post(){var t=document.getElementById('tok').value.trim();
 var r=await fetch('/import',{method:'POST',headers:{'content-type':'application/json'},
 body:JSON.stringify({token:t})});
 document.getElementById('msg').textContent=(await r.json()).message;}
</script>
<hr><small>☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™</small>
</body></html>"""


def skill_text():
    parts = []
    core = ROOT / "skill.md"
    if core.exists():
        parts.append(core.read_text())
    skills = ROOT / "skills"
    if skills.exists():
        for f in sorted(skills.glob("*.md")):
            parts.append(f"\n# Skill: {f.name}\n{f.read_text()}")
    return "\n".join(parts)


def system_prefix(tools):
    defs = [{"name": t.get("function", {}).get("name") or t.get("name"),
             "description": t.get("function", {}).get("description"),
             "parameters": t.get("function", {}).get("parameters")} for t in (tools or [])]
    return f"{skill_text()}\n\n[Available tools]\n{json.dumps(defs, ensure_ascii=False)}"


def chat_id():
    return "chatcmpl-" + uuid.uuid4().hex[:12]


def chunk(cid, created, model, delta, finish=None):
    return {"id": cid, "object": "chat.completion.chunk", "created": created, "model": model,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}


_last_call = 0.0


def complete_with_retry(prompt, thinking=False):
    """Throttle slightly and retry transient hCaptcha/PoW challenges."""
    global _last_call
    last_error = None
    for attempt in range(3):
        gap = time.time() - _last_call
        if gap < 1.5:
            time.sleep(1.5 - gap)
        _last_call = time.time()
        try:
            return SESSION.completion(prompt, thinking)["full"]
        except Exception as e:
            last_error = e
            if "CHALLENGE_REQUIRED" in str(e) and attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            raise
    raise last_error


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("access-control-allow-origin", "*")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("access-control-allow-origin", "*")
        self.send_header("access-control-allow-methods", "POST, GET, OPTIONS")
        self.send_header("access-control-allow-headers", "content-type")
        self.send_header("content-length", "0")
        self.end_headers()

    def send_sse(self, obj):
        self.wfile.write(("data: " + json.dumps(obj, ensure_ascii=False) + "\n\n").encode())

    def do_GET(self):
        if self.path == "/login":
            body = LOGIN_HTML.encode()
            self.send_response(200)
            self.send_header("content-type", "text/html; charset=utf-8")
            self.send_header("access-control-allow-origin", "*")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        if self.path == "/health":
            return self.send_json(200, {"ok": True, "model": MODEL,
                                        "token": "set" if SESSION.data.get("authorization") else "missing",
                                        "cookies": len(SESSION.data.get("cookies", []))})
        if self.path == "/v1/models":
            return self.send_json(200, {"object": "list", "data": [
                {"id": MODEL, "object": "model", "created": int(time.time()), "owned_by": "deepseek-web"},
                {"id": "deepseek-chat", "object": "model", "created": int(time.time()), "owned_by": "deepseek-web"},
            ]})
        self.send_json(404, {"error": {"message": "not found"}})

    def do_POST(self):
        length = int(self.headers.get("content-length", 0))
        raw = self.rfile.read(length) if length else b""
        if self.path == "/import":
            try:
                data = json.loads(raw.decode("utf-8", "replace"))
            except Exception:
                data = {k: v[0] for k, v in parse_qs(raw.decode("utf-8", "replace")).items()}
            token = str(data.get("token") or "").strip()
            if not token:
                return self.send_json(400, {"ok": False, "message": "missing token"})
            cookies = []
            ck = data.get("cookie") or ""
            if isinstance(ck, str):
                for pair in ck.split(";"):
                    if "=" in pair:
                        n, v = pair.strip().split("=", 1)
                        cookies.append({"name": n, "value": v, "domain": ".deepseek.com"})
            payload = {
                "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "authorization": token.replace("Bearer ", "").strip(),
                "cookies": cookies,
                "headers": {"user-agent": str(data.get("ua") or "")},
            }
            SESSION_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2))
            os.chmod(SESSION_FILE, 0o600)
            SESSION.__init__()
            return self.send_json(200, {"ok": True, "message": "CONNECTED — session saved"})
        try:
            body = json.loads(raw) if raw else {}
        except Exception as e:
            return self.send_json(400, {"error": {"message": str(e)}})

        if self.path == "/admin/reload":
            SESSION.__init__()
            return self.send_json(200, {"ok": True, "reloaded": True})

        if self.path != "/v1/chat/completions":
            return self.send_json(404, {"error": {"message": "not found"}})

        model = body.get("model") or MODEL
        thinking = "reasoner" in model.lower() or body.get("thinking") is True
        tools = body.get("tools") or []
        prompt = messages_to_prompt(body.get("messages"), system_prefix(tools))
        if not prompt.strip():
            return self.send_json(400, {"error": {"message": "empty prompt"}})

        try:
            if body.get("stream"):
                cid, created = chat_id(), int(time.time())
                self.send_response(200)
                self.send_header("content-type", "text/event-stream")
                self.send_header("cache-control", "no-cache")
                self.end_headers()
                self.wfile.write(b": deepseek-web-bridge\n\n")
                self.send_sse(chunk(cid, created, model, {"role": "assistant", "content": ""}))
                parsed = parse_tool_output(complete_with_retry(prompt, thinking), tools)
                text = parsed["text"]
                if parsed["errors"]:
                    text += "\n" + format_invalid_call(parsed["errors"])
                if text:
                    self.send_sse(chunk(cid, created, model, {"content": text}))
                if parsed["calls"]:
                    self.send_sse(chunk(cid, created, model, {"tool_calls": parsed["calls"]}))
                finish = "tool_calls" if parsed["calls"] else "stop"
                self.send_sse(chunk(cid, created, model, {}, finish))
                self.wfile.write(b"data: [DONE]\n\n")
                return self.wfile.flush()

            raw = complete_with_retry(prompt, thinking)
            parsed = parse_tool_output(raw, tools)
            if parsed["errors"]:
                print("[py-bridge] invalid raw:", repr(raw), parsed["errors"], flush=True)
            text = parsed["text"]
            if parsed["errors"]:
                text += "\n" + format_invalid_call(parsed["errors"])
            msg = {"role": "assistant", "content": text or None}
            if parsed["calls"]:
                msg["tool_calls"] = parsed["calls"]
            self.send_json(200, {
                "id": chat_id(), "object": "chat.completion", "created": int(time.time()), "model": model,
                "choices": [{"index": 0, "message": msg,
                             "finish_reason": "tool_calls" if parsed["calls"] else "stop"}],
                "usage": {"prompt_tokens": len(prompt), "completion_tokens": len(text),
                          "total_tokens": len(prompt) + len(text)},
            })
        except Exception as e:
            self.send_json(500, {"error": {"message": str(e)}})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8202
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"[py-bridge] http://127.0.0.1:{port}/v1", flush=True)
    server.serve_forever()
