#!/usr/bin/env python3
"""build.py VIDEO [OUTDIR]: write the controller input that plays VIDEO inside SMB."""
import sys
from pathlib import Path
import numpy as np
from asm import player
from ba import audio, mesen, run, stream, video

TAIL = 2   # black pictures after the end, so the player never runs dry before capture stops

def build(src, outdir=None):
    out = Path(outdir or mesen.TMP / "out")
    out.mkdir(parents=True, exist_ok=True)
    m = video.matcher()
    pictures = [m.match(f) for f in video.frames_from(str(src))]
    if not pictures:
        raise RuntimeError(f"no video frames in {src}")
    n = len(pictures)
    pictures += [m.match(np.zeros((120, 160)))] * TAIL
    size = stream.samples_needed(len(pictures))
    pcm = audio.samples(str(src), stream.source_times(n))
    data = stream.encode(player.build()) + stream.movie(pictures, pcm.ljust(size, b"\x40"))
    (out / "stream.bin").write_bytes(data)
    frames = run.input_frames(2 * len(pictures) + 100)
    (out / "movie.bin").write_bytes(bytes(b for f in frames for b in f))
    (out / "pictures").write_text(str(n))
    return out

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = build(sys.argv[1], *sys.argv[2:3])
    print(f"wrote {out}/stream.bin and {out}/movie.bin")
