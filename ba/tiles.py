"""The game's own 8x8 tiles: CHR ROM, second pattern table."""
import numpy as np

def load(rom):
    """(256, 8, 8) array of 2-bit pixels."""
    chr_ = np.frombuffer(rom[16 + 32768 + 4096:16 + 32768 + 8192], np.uint8).reshape(256, 2, 8)
    bits = np.unpackbits(chr_, axis=2).reshape(256, 2, 8, 8)
    return bits[:, 0] + 2 * bits[:, 1]
