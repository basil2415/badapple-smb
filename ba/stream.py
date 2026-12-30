"""The bytes the console reads: one entry per $4016/$4017 read, two data lines each.

The console combines four reads as r0<<6 ^ r1<<4 ^ r2<<2 ^ r3. A real port read
also has bit 6 set (open bus), which survives from r3, so bytes are sent XOR $40.
"""
from asm import player

CPU_HZ = 1789772.7
FPS = CPU_HZ / player.FRAME_CYCLES
RATE = player.SAMPLES * FPS
ROWS_PER_HALF = player.VIDEO // 20

def encode(data):
    out = bytearray()
    for b in data:
        x = b ^ 0x40
        out += bytes((x >> 6, x >> 4 & 3, x >> 2 & 3, x & 3))
    return bytes(out)

def encode_frames(halves, samples):
    """One entry of `halves` (160 tile bytes) per console frame, in the player's read order."""
    assert len(samples) == len(halves) * player.SAMPLES
    out = bytearray()
    for i, half in enumerate(halves):
        s = samples[i * player.SAMPLES:(i + 1) * player.SAMPLES]
        v, n = player.VB_SAMPLES, player.VIDEO
        assert len(half) == n
        out += s[:v]
        for audio_byte, tile in zip(s[v:v + n], half):
            out += bytes((audio_byte, tile))
        out += s[v + n:]
    return encode(out)

def samples_needed(pictures):
    return pictures * 2 * player.SAMPLES

def source_times(pictures):
    """When each audio sample is heard, in seconds from the start of the source."""
    frames = 2 * pictures + 2
    cycles = player.sample_cycles(frames)[2 * player.SAMPLES:]
    return [(c - 2 * player.FRAME_CYCLES) / CPU_HZ for c in cycles]

def movie(pictures, samples):
    """Stream for a list of (15, 20) tile arrays and the audio that goes with them.

    A picture appears two frames after its first byte is read, so the audio is
    delayed by the same two frames.
    """
    assert len(samples) == samples_needed(len(pictures))
    pad = bytes([player.BLANK]) * (player.VIDEO - 140)
    halves = []
    for p in pictures:
        halves += [bytes(p[:ROWS_PER_HALF].reshape(-1)), bytes(p[ROWS_PER_HALF:].reshape(-1)) + pad]
    halves += [bytes([player.BLANK]) * player.VIDEO] * 2
    silence = bytes([64]) * (2 * player.SAMPLES)
    return encode_frames(halves, silence + bytes(samples))
