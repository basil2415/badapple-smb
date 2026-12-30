"""Approximate the NES sound chip from a log of register writes (cycle, address, value).

Covers what Super Mario Bros. uses: two pulse channels with envelope and sweep,
triangle, noise, and the direct output level. No sample playback or filtering.
"""
import numpy as np

CPU_HZ = 1789772.7
LENGTH = (10, 254, 20, 2, 40, 4, 80, 6, 160, 8, 60, 10, 14, 12, 26, 14,
          12, 16, 24, 18, 48, 20, 96, 22, 192, 24, 72, 26, 16, 28, 32, 30)
NOISE = (4, 8, 16, 32, 64, 96, 128, 160, 202, 254, 380, 508, 762, 1016, 2034, 4068)
DUTY = ((0, 1, 0, 0, 0, 0, 0, 0), (0, 1, 1, 0, 0, 0, 0, 0), (0, 1, 1, 1, 1, 0, 0, 0), (1, 0, 0, 1, 1, 1, 1, 1))
TRIANGLE = tuple(range(15, -1, -1)) + tuple(range(16))

class Channel:
    def __init__(self):
        self.reg = [0, 0, 0, 0]
        self.enabled = False
        self.length = self.decay = self.divider = self.sweep_divider = self.linear = 0
        self.start = self.reload_sweep = self.reload_linear = False
        self.phase, self.shift = 0.0, 1

    def period(self):
        return self.reg[2] | (self.reg[3] & 7) << 8

    def write(self, i, v):
        self.reg[i] = v
        if i == 1:
            self.reload_sweep = True
        if i == 3:
            if self.enabled:
                self.length = LENGTH[v >> 3]
            self.start = self.reload_linear = True

    def volume(self):
        return self.reg[0] & 15 if self.reg[0] & 0x10 else self.decay

    def envelope(self):
        if self.start:
            self.start, self.decay, self.divider = False, 15, self.reg[0] & 15
        elif self.divider:
            self.divider -= 1
        else:
            self.divider = self.reg[0] & 15
            if self.decay:
                self.decay -= 1
            elif self.reg[0] & 0x20:
                self.decay = 15

    def count_linear(self):
        if self.reload_linear:
            self.linear = self.reg[0] & 0x7F
        elif self.linear:
            self.linear -= 1
        if not self.reg[0] & 0x80:
            self.reload_linear = False

    def count_length(self, halt):
        if self.length and not self.reg[0] & halt:
            self.length -= 1

    def target(self, ones_complement):
        change = self.period() >> (self.reg[1] & 7)
        if self.reg[1] & 8:
            change = -change - ones_complement
        return self.period() + change

    def sweep(self, ones_complement):
        target = self.target(ones_complement)
        if not self.sweep_divider and self.reg[1] & 0x80 and self.reg[1] & 7 and 8 <= self.period() and target <= 0x7FF:
            self.reg[2], self.reg[3] = target & 0xFF, self.reg[3] & 0xF8 | max(target, 0) >> 8
        if not self.sweep_divider or self.reload_sweep:
            self.sweep_divider, self.reload_sweep = self.reg[1] >> 4 & 7, False
        else:
            self.sweep_divider -= 1

def render(writes, seconds, rate):
    """Float samples for `writes` [(cycle, address, value)], times counted from cycle 0."""
    p1, p2, tri, noise = chans = [Channel() for _ in range(4)]
    out = np.zeros(int(seconds * rate), np.float32)
    step, quarter, level, w = CPU_HZ / rate, 0, 0, 0
    next_quarter = CPU_HZ / 240
    for n in range(len(out)):
        now = n * step
        while w < len(writes) and writes[w][0] <= now:
            _, a, v = writes[w]
            w += 1
            if 0x4000 <= a <= 0x400F:
                chans[(a - 0x4000) // 4].write(a % 4, v)
            elif a == 0x4011:
                level = v & 0x7F
            elif a == 0x4015:
                for i, c in enumerate(chans):
                    c.enabled = bool(v >> i & 1)
                    if not c.enabled:
                        c.length = 0
        if now >= next_quarter:
            next_quarter += CPU_HZ / 240
            quarter += 1
            p1.envelope(); p2.envelope(); noise.envelope(); tri.count_linear()
            if quarter % 2 == 0:
                for c in (p1, p2, noise):
                    c.count_length(0x20)
                tri.count_length(0x80)
                p1.sweep(1); p2.sweep(0)
        pulses = 0
        for i, c in enumerate((p1, p2)):
            t = c.period()
            c.phase = (c.phase + step / (2 * (t + 1))) % 8
            if c.length and t >= 8 and c.target(1 - i) <= 0x7FF and DUTY[c.reg[0] >> 6][int(c.phase)]:
                pulses += c.volume()
        t = tri.period()
        if tri.length and tri.linear and t >= 2:
            tri.phase = (tri.phase + step / (t + 1)) % 32
        noise.phase += step
        period = NOISE[noise.reg[2] & 15]
        tap = 6 if noise.reg[2] & 0x80 else 1
        while noise.phase >= period:
            noise.phase -= period
            bit = (noise.shift ^ noise.shift >> tap) & 1
            noise.shift = noise.shift >> 1 | bit << 14
        hiss = noise.volume() if noise.length and not noise.shift & 1 else 0
        tnd = TRIANGLE[int(tri.phase)] / 8227 + hiss / 12241 + level / 22638
        out[n] = (95.88 / (8128 / pulses + 100) if pulses else 0) + (159.79 / (1 / tnd + 100) if tnd else 0)
    return out
