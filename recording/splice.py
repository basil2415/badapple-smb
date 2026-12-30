"""One-off used for the published video: put the sound Mesen played on capture.py's video.

The `spans` below are the stall-free stretches of that one recording; another recording needs its own."""
import subprocess, sys, wave
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ba import stream
g, out = Path("/tmp/badapple/gui"), Path("/tmp/badapple/out")
R = 44100
def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(R), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<i2").astype(np.float64)
rec, synth = load(g / "full.wav"), load(out / "sound.wav")
def count(name):
    b, i, n = (out / name).read_bytes(), 0, 0
    while i < len(b):
        i += 8 + int.from_bytes(b[i + 4:i + 8], "little"); n += 1
    return n
fps = stream.FPS / 2
G, F = int(count("game") / fps * R), int(count("fast") / fps * R)

def find(piece, lo, hi):
    """Position in rec[lo:hi] that best matches `piece`, and the correlation there."""
    a = piece - piece.mean(); hay = rec[lo:hi] - rec[lo:hi].mean()
    n = 1 << int(np.ceil(np.log2(len(a) + len(hay))))
    c = np.fft.irfft(np.fft.rfft(hay, n) * np.conj(np.fft.rfft(a, n)), n)[:len(hay) - len(a)]
    i = int(np.argmax(c))
    s = hay[i:i + len(a)]
    return lo + i, float(a @ s / np.sqrt((a @ a) * (s @ s)))

g0, cg = find(synth[5 * R:35 * R], 0, 60 * R)
g0 -= 5 * R
apple = synth[G + F:]
g0 = int(1.080 * R)           # game section: offset is steady (1.07-1.10 s in every 5 s chunk)
base = int(66.0 * R)
def lag(s, L=R):
    p, c = find(apple[s:s + L], s + base - int(.3 * R), s + L + base + int(.6 * R))
    return p - s, c
# Mesen stalled three times while recording, so the offset is piecewise constant.
spans = [(0, 21), (23, 31), (32, 33), (34.5, len(apple) / R - 1.5)]
pts = []
for lo, hi in spans:
    t = np.arange(lo, hi + 0.01, 0.5 if hi - lo < 40 else 3.0)
    v = [lag(int(x * R)) for x in t]
    good = [(int(x * R) + R // 2, p) for x, (p, c) in zip(t, v) if c > 0.4]
    med = np.median([p for _, p in good])
    bad = [(round(x / R, 1), round(p / R, 3)) for x, p in good if abs(p - med) > .012 * R]
    print('dropped', bad)
    good = [(x, p) for x, p in good if abs(p - med) <= .012 * R]
    pts.append((np.array([x for x, _ in good]), np.array([p for _, p in good])))
    print(f"span {lo}-{hi:.1f}: offset {min(p for _, p in good) / R:.3f}..{max(p for _, p in good) / R:.3f}")
def norm(x): return (x - x.mean()) / (x.std() + 1)
def mismatch(at, off):
    n = R // 100
    return np.abs(norm(rec[at + off:at + off + n]) - norm(apple[at:at + n])).mean()
cuts = []
for i in range(3):
    lo, hi = int((spans[i][1]) * R), int((spans[i + 1][0] + 1) * R)
    ats = np.arange(lo, hi, R // 100)
    before = np.array([mismatch(t, int(pts[i][1][-1])) for t in ats])
    after = np.array([mismatch(t, int(pts[i + 1][1][0])) for t in ats])
    k = int(np.argmin([before[:j].sum() + after[j:].sum() for j in range(len(ats))]))
    cuts.append(int(ats[k])); print(f"step {i + 1} at song {ats[k] / R:.2f}s")
def take(pos):
    return np.interp(pos, np.arange(len(rec)), rec, left=0, right=0)
n = np.arange(len(apple))
parts = [take(n + np.interp(n, x, p)) for x, p in pts]
song = parts[0]
for i, c in enumerate(cuts):
    w = np.clip((n - c) / (0.005 * R) + 0.5, 0, 1)     # 5 ms crossfade, no click
    song = song * (1 - w) + parts[i + 1] * w
track = np.concatenate([take(g0 + np.arange(G)), np.zeros(F), song])
# check: every 3 s of the finished track against the video's own timeline
worst = []
for t in range(0, len(apple) - R, 3 * R):
    hay = track[G + F:]
    lo = max(0, t - R // 2); h = hay[lo:t + R + R // 2]; a = apple[t:t + R] - apple[t:t + R].mean()
    if a.std() < 200: continue
    m = 1 << int(np.ceil(np.log2(len(a) + len(h))))
    c = np.fft.irfft(np.fft.rfft(h - h.mean(), m) * np.conj(np.fft.rfft(a, m)), m)[:len(h) - len(a)]
    j = int(np.argmax(c)); seg = h[j:j + len(a)] - h[j:j + len(a)].mean()
    q = a @ seg / np.sqrt((a @ a) * (seg @ seg))
    worst.append((abs(lo + j - t) / R * 1000, t / R, q))
worst.sort(reverse=True)
print(f"checked {len(worst)} windows; errors over 8 ms (ms, at s, match):", [(round(e, 1), round(t), round(float(q), 2)) for e, t, q in worst if e > 8])
track *= 0.89 * 32767 / np.abs(track).max()       # one gain for everything, so the balance is Mesen's
with wave.open(str(g / "mesen_track.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes(track.astype("<i2").tobytes())
dst = str(Path(__file__).resolve().parents[1] / "badapple.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out / "badapple.mp4"), "-i", str(g / "mesen_track.wav"),
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", dst], check=True)
print("wrote", dst)
