"""Fast checks in a bare 6502: exact frame length and the order of controller reads."""
import unittest
from py65.devices.mpu6502 import MPU
from asm import player
from ba import stream

class Bus(list):
    def __init__(self, data):
        super().__init__([0] * 65536)
        self.data, self.pos, self.log, self.cpu = data, 0, [], None
    def __getitem__(self, a):
        if a == 0x2002:
            return 0x80
        if a in (0x4016, 0x4017):
            self.pos += 1
            return 0x40 | (self.data[self.pos - 1] if self.pos <= len(self.data) else 0)
        return super().__getitem__(a)
    def __setitem__(self, a, v):
        if a in (0x2000, 0x2006, 0x2007, 0x4011):
            self.log.append((self.cpu.processorCycles, a, v))
        super().__setitem__(a, v)

def simulate(data, frames):
    code = player.build()
    bus = Bus(data)
    bus[player.ORG:player.ORG + len(code)] = list(code)
    cpu = bus.cpu = MPU(memory=bus, pc=player.ORG)
    starts = []
    while len(starts) <= frames:
        if cpu.pc == player.frame_address():
            starts.append((cpu.processorCycles, bus.pos, len(bus.log)))
        cpu.step()
    return bus, starts

class Timing(unittest.TestCase):
    def test_frames_average_29780_and_a_half_cycles(self):
        _, starts = simulate(b"", 8)
        lengths = [b[0] - a[0] for a, b in zip(starts, starts[1:])]
        self.assertEqual(sum(lengths), 8 * 59561 // 2, lengths)
        self.assertLessEqual(max(lengths) - min(lengths), 1, lengths)

    def test_samples_and_video_bytes_arrive_as_encoded(self):
        samples = bytes((i * 7) % 128 for i in range(player.SAMPLES * 4))
        halves = [bytes((h * 31 + i) % 256 for i in range(player.VIDEO)) for h in range(4)]
        bus, starts = simulate(stream.encode_frames(halves, samples), 4)
        played = [v for _, a, v in bus.log[starts[0][2]:starts[4][2]] if a == 0x4011]
        self.assertEqual(bytes(played), samples)
        ppu = [v for _, a, v in bus.log[starts[1][2]:starts[4][2]] if a == 0x2007]
        self.assertEqual(bytes(ppu), b"".join(halves[:3]))

    def test_tiles_are_written_only_during_vblank(self):
        bus, starts = simulate(b"", 4)
        for start, _, first in starts[:4]:
            late = [c - start for c, a, _ in bus.log[first:] if a in (0x2006, 0x2007) and start <= c < start + 29000 and c - start > 2250]
            self.assertEqual(late, [])

class SampleTimes(unittest.TestCase):
    def test_predicted_times_match_the_writes(self):
        bus, starts = simulate(b"", 4)
        writes = [c - starts[0][0] for c, a, _ in bus.log[starts[0][2]:starts[4][2]] if a == 0x4011]
        predicted = player.sample_cycles(4)
        self.assertEqual(len(predicted), len(writes))
        self.assertLessEqual(max(abs(p - w) for p, w in zip(predicted, writes)), 1)
