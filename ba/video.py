"""Turn 160x120 grey pictures into the nearest tiles the game already has."""
import os, subprocess
from functools import lru_cache
from pathlib import Path
import numpy as np
from . import stream, tiles

GREYS = np.array([0, 100, 175, 255], np.float32)   # how asm/player.py's palette looks

class Matcher:
    def __init__(self, rom):
        self.pixels = GREYS[tiles.load(rom)].reshape(256, 64)
        self.norm = (self.pixels ** 2).sum(1)

    def match(self, img):
        """(120, 160) grey image -> (15, 20) tile numbers."""
        cells = np.asarray(img, np.float32).reshape(15, 8, 20, 8).swapaxes(1, 2).reshape(300, 64)
        score = self.norm[None, :] - 2 * cells @ self.pixels.T
        return score.argmin(1).astype(np.uint8).reshape(15, 20)

    def render(self, t):
        return self.pixels[t].reshape(15, 20, 8, 8).swapaxes(1, 2).reshape(120, 160)

@lru_cache
def matcher():
    return Matcher(Path(os.environ["SMB_ROM"]).read_bytes())

def frames_from(path, fps=stream.FPS / 2):
    """Yield (120, 160) grey frames of a video file."""
    vf = f"fps={fps:.6f},scale=160:120:force_original_aspect_ratio=decrease,pad=160:120:-1:-1,format=gray"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", vf, "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    while True:
        buf = p.stdout.read(160 * 120)
        if len(buf) < 160 * 120:
            break
        yield np.frombuffer(buf, np.uint8).reshape(120, 160)
    if p.wait() != 0:
        raise RuntimeError(f"ffmpeg could not read {path}")
