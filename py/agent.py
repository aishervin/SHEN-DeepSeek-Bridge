#!/usr/bin/env python3
# ☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™
# Trademark notice: SHΞN™ and SHΞЯVIN™ are trademarks of the author.
"""Standalone Python terminal agent: DeepSeek web -> local tool execution."""
from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from pathlib import Path

from protocol import format_invalid_call, parse_tool_output

URL = "http://127.0.0.1:8202/v1"
MAX_TURNS = 20

TOOLS = [
    {"type": "function", "function": {"name": "shell", "description": "Run a shell command.", "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {"name": "execute", "description": "Alias of shell.", "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {"name": "read", "description": "Read a text file.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "offset": {"type": "integer"}, "limit": {"type": "integer"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "write", "description": "Write a whole file.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}},
    {"type": "function", "function": {"name": "edit", "description": "Replace exact text in a file.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "oldString": {"type": "string"}, "newString": {"type": "string"}}, "required": ["path", "oldString", "newString"]}}},
    {"type": "function", "function": {"name": "grep", "description": "Search files.", "parameters": {"type": "object", "properties": {"pattern": {"type": "string"}, "path": {"type": "string"}}, "required": ["pattern"]}}},
    {"type": "function", "function": {"name": "glob", "description": "Find files by name.", "parameters": {"type": "object", "properties": {"pattern": {"type": "string"}, "path": {"type": "string"}}, "required": ["pattern"]}}},
]


def run(cmd):
    try:
        p = subprocess.run(cmd, shell=True, cwd=Path.cwd(), capture_output=True, text=True, timeout=60)
        return (p.stdout + p.stderr).strip()
    except Exception as e:
        return str(e)


def execute_tool(name, args):
    root = Path.cwd()
    if name in ("shell", "execute", "bash"):
        return run(str(args.get("command", "")))
    if name == "read":
        p = root / str(args.get("path", ""))
        if not p.exists():
            return f"error: file not found: {p}"
        lines = p.read_text(errors="replace").split("\n")
        start = max(0, int(args.get("offset", 1)) - 1)
        end = start + int(args["limit"]) if args.get("limit") else len(lines)
        return "\n".join(f"{start+i+1}\t{l}" for i, l in enumerate(lines[start:end]))
    if name == "write":
        p = root / str(args.get("path", ""))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(str(args.get("content", "")))
        return f"written {p}"
    if name == "edit":
        p = root / str(args.get("path", ""))
        src = p.read_text()
        old = str(args.get("oldString", ""))
        if old not in src:
            return f"error: oldString not found verbatim in {p}"
        p.write_text(src.replace(old, str(args.get("newString", "")), 1))
        return f"edited {p}"
    if name == "grep":
        pattern, path = str(args.get("pattern", "")), str(args.get("path", "."))
        return run(f"grep -rn --exclude-dir=.git --exclude-dir=node_modules -m 50 -- {json.dumps(pattern)} {json.dumps(path)}")
    if name == "glob":
        pattern, path = str(args.get("pattern", "*")), str(args.get("path", "."))
        return run(f"find {json.dumps(path)} -name {json.dumps(pattern)} -type f | head -100")
    return f"error: no local executor for {name}"


def chat(messages):
    req = urllib.request.Request(
        URL + "/chat/completions",
        data=json.dumps({"model": "deepseek-web-chat", "messages": messages, "tools": TOOLS, "stream": False}).encode(),
        headers={"content-type": "application/json", "authorization": "Bearer local"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=240) as r:
        return json.loads(r.read())


def main():
    prompt = " ".join(sys.argv[1:])
    if not prompt:
        print("usage: python3 agent.py \"task\"", file=sys.stderr)
        sys.exit(2)
    messages = [{"role": "user", "content": prompt}]
    print(f"DeepSeek Web Agent (Python, local tools, cwd={Path.cwd()})\n")
    for _ in range(MAX_TURNS):
        data = chat(messages)
        msg = (data.get("choices") or [{}])[0].get("message") or {}
        content = msg.get("content") or ""
        calls = msg.get("tool_calls") or []
        if not calls and ("<tool_call>" in content or "DSML" in content):
            parsed = parse_tool_output(content, TOOLS)
            calls = parsed["calls"]
            if parsed["errors"]:
                content += "\n" + format_invalid_call(parsed["errors"])
        if content.strip():
            print(content.strip())
        if not calls:
            break
        messages.append({"role": "assistant", "content": content, "tool_calls": calls})
        for call in calls:
            fn = call.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except Exception:
                args = {}
            name = fn.get("name")
            print(f"\n  ⚙ {name}({json.dumps(args, ensure_ascii=False)})")
            result = execute_tool(name, args)
            print("  → " + result[:600] + (" …" if len(result) > 600 else ""))
            messages.append({"role": "tool", "name": name, "content": result})
        print()


if __name__ == "__main__":
    main()
