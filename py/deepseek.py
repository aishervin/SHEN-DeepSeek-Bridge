# ☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™
# Trademark notice: SHΞN™ and SHΞЯVIN™ are trademarks of the author.
"""Minimal DeepSeek Web API client — session cookies + PoW, no API key, no browser."""
from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

from pow import make_header

HOME_DIR = Path(os.environ.get("SHEN_DEEPSEEK_HOME", str(Path.home() / ".config/shen-deepseek")))
DEFAULT_SESSION = HOME_DIR / "session.json"
API = "https://chat.deepseek.com/api/v0"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36")


class Session:
    def __init__(self, path: Path = DEFAULT_SESSION):
        if not path.exists():
            raise RuntimeError(f"no session at {path} — log in once via VNC, then capture it")
        self.data = json.loads(path.read_text())
        self.path = path

    def headers(self, extra: dict | None = None) -> dict:
        h = {
            "accept": self.data.get("headers", {}).get("accept", "*/*"),
            "accept-language": self.data.get("headers", {}).get("accept-language", "en-US,en;q=0.9"),
            "content-type": "application/json",
            "charset": "utf-8",
            "origin": "https://chat.deepseek.com",
            "referer": "https://chat.deepseek.com/",
            "user-agent": self.data.get("headers", {}).get("user-agent", UA),
            "cookie": "; ".join(
                f"{c['name']}={c['value']}" for c in self.data.get("cookies", [])
                if c.get("domain", "").endswith("deepseek.com")
            ),
        }
        for k, v in self.data.get("headers", {}).items():
            if k.startswith("x-") and k not in ("x-ds-pow-response", "x-hif-leim"):
                h[k] = v
        if self.data.get("authorization"):
            h["authorization"] = "Bearer " + self.data["authorization"]
        if extra:
            h.update(extra)
        return h

    def _post(self, path: str, body: dict, extra: dict | None = None):
        req = urllib.request.Request(
            API + path, data=json.dumps(body).encode(), headers=self.headers(extra), method="POST"
        )
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read().decode()

    def create_chat(self) -> str:
        data = json.loads(self._post("/chat_session/create", {"name": ""}))
        if data.get("code", 0) != 0:
            raise RuntimeError(f"session create failed: {str(data)[:200]}")
        return str(
            data.get("data", {}).get("biz_data", {}).get("chat_session", {}).get("id")
            or data.get("data", {}).get("biz_data", {}).get("id")
            or data.get("data", {}).get("id")
        )

    def pow_header(self) -> str:
        data = json.loads(self._post("/chat/create_pow_challenge", {"target_path": "/api/v0/chat/completion"}))
        if data.get("code", 0) != 0:
            raise RuntimeError(f"pow challenge failed: {str(data)[:200]}")
        challenge = (data.get("data", {}).get("biz_data", {}).get("challenge")
                     or data.get("data", {}).get("challenge") or data.get("challenge"))
        if not challenge:
            raise RuntimeError("no challenge in response")
        return make_header(challenge)

    def completion(self, prompt: str, thinking: bool = False, on_delta=None) -> dict:
        chat_id = self.create_chat()
        pow = self.pow_header()
        body = {
            "chat_session_id": chat_id,
            "parent_message_id": None,
            "model_type": "default",
            "prompt": prompt,
            "ref_file_ids": [],
            "thinking_enabled": thinking,
            "search_enabled": False,
            "action": None,
            "preempt": False,
        }
        req = urllib.request.Request(
            API + "/chat/completion", data=json.dumps(body).encode(),
            headers=self.headers({"accept": "text/event-stream", "x-ds-pow-response": pow}),
            method="POST",
        )
        full, reasoning = "", ""
        snapshot_used = False
        skip_events = {"ready", "update_session", "update_chat_status", "title", "close", "error"}
        event = ""
        with urllib.request.urlopen(req, timeout=180) as r:
            for raw in r:
                line = raw.decode("utf-8", "replace").rstrip("\r\n")
                if not line.startswith("event:") and not line.startswith("data:"):
                    # Plain JSON error frame (e.g. CHALLENGE_REQUIRED), not SSE.
                    try:
                        err = json.loads(line)
                        if err.get("code", 0) != 0:
                            raise RuntimeError(f"DeepSeek {err.get('code')}: {err.get('msg')} {str(err.get('data', ''))[:300]}")
                    except (ValueError, TypeError):
                        pass
                if line.startswith("event:"):
                    event = line[6:].strip()
                    continue
                if not line.startswith("data:"):
                    continue
                if event in skip_events:
                    event = ""
                    continue
                event = ""
                payload = line[5:].strip()
                if not payload or payload == "[DONE]":
                    continue
                try:
                    obj = json.loads(payload)
                except Exception:
                    continue
                frags = (obj.get("v") or {}).get("response", {}).get("fragments") if isinstance(obj.get("v"), dict) else None
                if isinstance(frags, list):
                    if snapshot_used:
                        continue
                    snapshot_used = True
                delta = ""
                if isinstance(obj.get("p"), str) and obj["p"].endswith("/content") and obj.get("o") == "APPEND":
                    delta = obj.get("v", "")
                elif obj.get("p") is None and isinstance(obj.get("v"), str):
                    delta = obj["v"]
                elif isinstance(frags, list):
                    delta = "".join(f.get("content", "") for f in frags if not str(f.get("type", "")).upper().startswith("THINK"))
                if delta:
                    full += delta
                    if on_delta:
                        on_delta(delta)
        return {"full": full, "reasoning": reasoning, "chat_id": chat_id}
