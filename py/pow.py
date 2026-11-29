# ☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™
# Trademark notice: SHΞN™ and SHΞЯVIN™ are trademarks of the author.
"""DeepSeekHashV1 PoW solver — Python orchestration + tiny compiled C kernel."""
from __future__ import annotations

import base64
import ctypes
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

# SHA3 round constants (same recurrence as noble-hashes / the DeepSeek wasm glue).
R = 1
PI, ROTL, IOTA = [], [], []
x, y = 1, 0
for rnd in range(24):
    x, y = y, (2 * x + 3 * y) % 5
    PI.append(2 * (5 * y + x))
    ROTL.append(((rnd + 1) * (rnd + 2) // 2) % 64)
    t = 0
    for j in range(7):
        R = ((R << 1) ^ ((R >> 7) * 0x71)) % 256
        if R & 2:
            t ^= 1 << ((1 << j) - 1)
    IOTA.append((t & 0xFFFFFFFF) | ((t >> 32) << 32))

_PI = (ctypes.c_int * 24)(*PI)
_ROTL = (ctypes.c_int * 24)(*ROTL)
_IOTA = (ctypes.c_uint64 * 24)(*IOTA)

_lib = ctypes.CDLL(str(HERE / "pow_fast.so"))
_lib.dsh_solve.argtypes = [
    ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_int,
    ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
    ctypes.POINTER(ctypes.c_uint64),
]
_lib.dsh_solve.restype = ctypes.c_int


def solve(challenge: str, salt: str, expire_at, signature: str, difficulty: int) -> int:
    target = bytes.fromhex(challenge)
    for prefix in (f"{salt}_{expire_at}_", f"{salt}_{signature}_"):
        raw = prefix.encode()
        answer = _lib.dsh_solve(target, raw, len(raw), int(difficulty), _PI, _ROTL, _IOTA)
        if answer >= 0:
            return answer
    return -1


def make_header(challenge: dict) -> str:
    answer = solve(
        challenge["challenge"], challenge["salt"], challenge.get("expire_at"),
        challenge.get("signature", ""), challenge.get("difficulty", 250000),
    )
    if answer < 0:
        raise RuntimeError("PoW solve failed")
    payload = {
        "algorithm": challenge.get("algorithm", "DeepSeekHashV1"),
        "challenge": challenge["challenge"],
        "salt": challenge["salt"],
        "answer": answer,
        "signature": challenge.get("signature", ""),
        "target_path": challenge.get("target_path", "/api/v0/chat/completion"),
    }
    return base64.b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode()
