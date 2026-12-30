"""Write bytes into zero page using the one instruction per frame the bug gives us.

Each frame the CPU runs `pad1, pad2, $00` at $06FC with A=$06, X=$FF, Y=$0E, so a
frame is an absolute-mode instruction on a zero-page address. Zero page $0E-$61 and
$A1-$EF is neither read nor written by the frozen game (lua/probe_free.lua).
"""
from collections import deque
from . import movie

IDLE = (0xCD, 0x00)          # CMP $0000: no effect, no Select/Start bits
STORES = {0x8E: 0xFF, 0x8C: 0x0E, 0x8D: 0x06}   # STX, STY, STA
OPS = {0xEE: lambda v: (v + 1) & 0xFF, 0xCE: lambda v: (v - 1) & 0xFF,
       0x0E: lambda v: (v << 1) & 0xFF, 0x4E: lambda v: v >> 1}
JMP = 0x4C
ENTRY_LINES = 3450           # movie lines 0..3449 reach the bug

def _recipes():
    best = {v: [op] for op, v in STORES.items()}
    queue = deque(best)
    while queue:
        v = queue.popleft()
        for op, f in OPS.items():
            if f(v) not in best:
                best[f(v)] = best[v] + [op]
                queue.append(f(v))
    return best

RECIPES = _recipes()

def unmasked(frames):
    """Insert idle frames so the game never strips Select/Start from a frame."""
    mask, out = [0, 0], []
    for frame in frames:
        if any(v & 0x30 & m for v, m in zip(frame, mask)):
            out.append(IDLE)
            mask = list(IDLE)
        out.append(frame)
        mask = list(frame)
    return out

def plan_writes(data, addr):
    assert 0 <= addr and addr + len(data) <= 0x100
    return unmasked([(op, addr + i) for i, b in enumerate(data) for op in RECIPES[b]])

def jump(addr):
    return (JMP, addr)

def entry_frames():
    return movie.load(str(movie.ROOT / "third_party/mario-3416.fm2"))[:ENTRY_LINES]
