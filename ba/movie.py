"""FM2 movies as a list of (pad1, pad2) bytes, bit 7=A ... bit 0=Right."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def load(path):
    def byte(s):
        # FM2 order is RLDUTSBA: character i is bit i.
        return sum(1 << i for i, c in enumerate(s) if c not in ". ")
    with open(path) as f:
        rows = [l.split("|") for l in f if l.startswith("|")]
    return [(byte(r[2]), byte(r[3])) for r in rows]
