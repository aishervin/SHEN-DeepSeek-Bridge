# ☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™
# Trademark notice: SHΞN™ and SHΞЯVIN™ are trademarks of the author.
"""Protocol layer: DeepSeek text output <-> OpenAI tool_calls (Python port)."""
from __future__ import annotations

import json
import re
import uuid

ALIASES = {
    "bash": ["shell", "execute", "bash"], "shell": ["shell", "execute", "bash"],
    "execute": ["execute", "shell", "bash"], "read_file": ["read", "read_file"],
    "write_file": ["write", "write_file"], "edit_file": ["edit", "edit_file"],
    "search": ["grep", "search", "glob"], "list_files": ["glob", "list"],
}


def tool_names(tools):
    return [t.get("function", {}).get("name") or t.get("name") for t in (tools or []) if isinstance(t, dict)]


def map_tool_name(name, tools):
    names = tool_names(tools)
    if name in names:
        return name
    for c in ALIASES.get(name, []):
        if c in names:
            return c
    return name


def strip_fences(text):
    return re.sub(r"(?m)^\s*```[a-zA-Z]*\s*$", "", str(text or ""))


def strip_dsml(text):
    return re.sub(r"<｜｜DSML｜｜[\s\S]*?(?:<\/?｜｜DSML｜｜(?:invoke|calls)>|$)", "", str(text or "")).strip()


def strip_tool_blocks(text):
    return strip_dsml(re.sub(r"<tool_call>[\s\S]*?</tool_call>", "", str(text or ""))).strip()


def _call(name, args):
    return {"id": "call_" + uuid.uuid4().hex[:10], "type": "function",
            "function": {"name": name, "arguments": json.dumps(args if args is not None else {}, ensure_ascii=False)}}


def _extract_json_calls(text, tools):
    out = []
    for m in re.finditer(r"<tool_call>\s*([\s\S]*?)\s*</tool_call>", text):
        try:
            obj = json.loads(m.group(1))
            out.append(_call(map_tool_name(obj.get("name"), tools), obj.get("arguments", {})))
        except Exception:
            pass
    return out


def _extract_dsml_calls(text, tools):
    out = []
    invoke = re.compile(r'<｜｜DSML｜｜\s*invoke\s+name="([^"]+)"[^>]*>([\s\S]*?)(?:<\/?｜｜DSML｜｜\s*invoke>|$)')
    param = re.compile(r'<｜｜DSML｜｜\s*parameter\s+name="([^"]+)"[^>]*>([\s\S]*?)(?:<\/?｜｜DSML｜｜\s*parameter>|$)')
    for m in invoke.finditer(text):
        args = {pm.group(1): pm.group(2) for pm in param.finditer(m.group(2))}
        out.append(_call(map_tool_name(m.group(1), tools), args))
    return out


def validate_call(call, tools):
    name = call["function"]["name"]
    defs = [t for t in (tools or []) if (t.get("function", {}).get("name") or t.get("name")) == name]
    if not defs:
        return f"unknown tool: {name}"
    try:
        args = json.loads(call["function"].get("arguments") or "{}")
    except Exception:
        return "arguments are not valid JSON"
    if not isinstance(args, dict):
        return "arguments must be a JSON object"
    schema = defs[0].get("function", {}).get("parameters") or defs[0].get("parameters") or {}
    for key in schema.get("required", []):
        if key not in args:
            return f"missing required argument: {key}"
    checks = {
        "string": lambda v: isinstance(v, str),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
        "array": lambda v: isinstance(v, list),
        "object": lambda v: isinstance(v, dict),
    }
    for key, spec in (schema.get("properties") or {}).items():
        if key not in args:
            continue
        want = spec.get("type")
        if want and want in checks and not checks[want](args[key]):
            return f"{key} must be {want}"
    return None


def parse_tool_output(raw, tools=None):
    text = strip_fences(raw)
    calls = _extract_json_calls(text, tools or []) + _extract_dsml_calls(text, tools or [])
    errors, valid = [], []
    for call in calls:
        reason = validate_call(call, tools or [])
        if reason:
            errors.append(f"{call['function']['name']}: {reason}")
        else:
            valid.append(call)
    return {"text": strip_tool_blocks(text), "calls": valid, "errors": errors}


def format_invalid_call(errors):
    return "[system]: invalid tool_call: " + "; ".join(errors)


def render_assistant_tool_calls(calls):
    blocks = []
    for tc in calls or []:
        fn = tc.get("function", {})
        try:
            args = json.loads(fn.get("arguments") or "{}")
        except Exception:
            args = {}
        blocks.append("<tool_call>\n" + json.dumps({"name": fn.get("name"), "arguments": args}, ensure_ascii=False) + "\n</tool_call>")
    return "\n".join(blocks)


def messages_to_prompt(messages, system_prefix=""):
    system = "\n".join(
        m.get("content", "") if isinstance(m.get("content"), str) else json.dumps(m.get("content"))
        for m in (messages or []) if m.get("role") == "system"
    )
    turns = []
    for m in (messages or []):
        if m.get("role") == "system":
            continue
        c = m.get("content", "")
        c = c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
        if m.get("role") == "tool":
            turns.append(f"[tool result: {m.get('name', 'tool')}] {c}")
        elif m.get("role") == "assistant" and m.get("tool_calls"):
            turns.append(f"Assistant: {c}\n{render_assistant_tool_calls(m['tool_calls'])}".strip())
        else:
            turns.append(f"{'Assistant' if m.get('role') == 'assistant' else 'User'}: {c}")
    head = "\n\n".join(x for x in (system_prefix, f"[System instructions]\n{system}" if system else "") if x)
    prompt = "\n\n".join(turns)
    return f"{head}\n\n{prompt}" if head else prompt
