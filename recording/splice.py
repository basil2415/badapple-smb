#!/usr/bin/env python3
"""splice.py [OUTDIR]: put the sound from record.py on capture.py's video, as OUTDIR/final.mp4.

The video has the code injection at 4x with no sound, so the game part and the Bad Apple part of
the recording are placed separately. Each is lined up with capture.py's rebuilt soundtrack, and the
script fails if the two drift apart anywhere in Bad Apple.
"""
import subprocess, sys, wave
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ba import mesen, stream

R = 44100

def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(R), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<i2").astype(np.float64)

def lag(piece, hay):
    """(offset of `piece` in `hay`, correlation there)."""
    a = piece - piece.mean()
    h = hay - hay.mean()
    size = 1 << int(np.ceil(np.log2(len(a) + len(h))))
    c = np.fft.irfft(np.fft.rfft(h, size) * np.conj(np.fft.rfft(a, size)), size)[:len(h) - len(a) + 1]
    i = int(np.argmax(c))
    s = h[i:i + len(a)] - h[i:i + len(a)].mean()
    return i, float(a @ s / (np.sqrt((a @ a) * (s @ s)) + 1e-9))

def loudness(x, step):
    return np.sqrt(np.add.reduceat(x * x, np.arange(0, len(x), step)))

def frames(path):
    """Number of screenshots in one of capture.py's recordings."""
    data, i, n = path.read_bytes(), 0, 0
    while i < len(data):
        i += 8 + int.from_bytes(data[i + 4:i + 8], "little")
        n += 1
    return n

def splice(outdir=None):
    out = Path(outdir or mesen.TMP / "out")
    rec, synth = load(out / "mesen.wav"), load(out / "sound.wav")
    G, F = (int(frames(out / k) / stream.FPS * R) for k in ("game", "fast"))
    apple = synth[G + F:]

    # Bad Apple: the recording holds the injection at normal speed, four times as long as the video.
    piece = apple[:min(10 * R, len(apple))]
    around = G + 4 * F
    lo = max(0, around - 10 * R)
    at, match = lag(piece, rec[lo:around + 20 * R])
    start = lo + at
    errors = []
    for s in range(0, len(apple) - R, 5 * R):
        if apple[s:s + R].std() < 200:
            continue
        lo = start + s - R // 2
        at, q = lag(apple[s:s + R], rec[max(0, lo):lo + 2 * R])
        if q > 0.6:
            errors.append(abs(max(0, lo) + at - start - s) / R * 1000)
    worst = max(errors, default=0)
    if match < 0.6 or worst > 8:
        raise RuntimeError(f"the recording does not line up: match {match:.2f}, worst error {worst:.1f} ms")

    # Game music: capture.py's version is only an approximation, so line up the loudness instead.
    step = R // 1000
    mine, theirs = loudness(synth[:G], step), loudness(rec[:G + 10 * R], step)
    at, gmatch = lag(mine[:-2000], theirs)
    game = at * step
    print(f"Bad Apple starts {start / R:.3f}s into the recording (match {match:.2f}, {len(errors)} windows, "
          f"worst {worst:.1f} ms); game starts {game / R:.3f}s (match {gmatch:.2f})")

    take = lambda first, n: np.pad(rec[first:first + n], (0, max(0, n - len(rec[first:first + n]))))
    track = np.concatenate([take(game, G), np.zeros(F), take(start, len(apple))])
    track *= 0.89 * 32767 / np.abs(track).max()      # one gain for everything, so the balance is Mesen's
    with wave.open(str(out / "final.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes(track.astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out / "badapple.mp4"), "-i", str(out / "final.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(out / "final.mp4")],
                   check=True)
    return out / "final.mp4"

if __name__ == "__main__":
    print(splice(*sys.argv[1:2]))
