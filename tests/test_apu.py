import unittest
import numpy as np
from ba import apu

def peak(pcm, rate):
    return np.argmax(np.abs(np.fft.rfft(pcm - pcm.mean()))) * rate / len(pcm)

class Apu(unittest.TestCase):
    def test_pulse_and_triangle_pitch(self):
        pulse = [(0, 0x4015, 1), (0, 0x4000, 0xBF), (0, 0x4002, 0xFD), (0, 0x4003, 0)]
        self.assertAlmostEqual(peak(apu.render(pulse, 1.0, 44100), 44100), 440.4, delta=3)
        tri = [(0, 0x4015, 4), (0, 0x4008, 0xFF), (0, 0x400A, 0x7E), (0, 0x400B, 0)]
        self.assertAlmostEqual(peak(apu.render(tri, 1.0, 44100), 44100), 440.4, delta=3)

    def test_disabled_channel_is_silent_and_length_runs_out(self):
        pulse = [(0, 0x4000, 0x9F), (0, 0x4002, 0xFD), (0, 0x4003, 0)]
        self.assertEqual(apu.render(pulse, 0.5, 44100).std(), 0)
        short = [(0, 0x4015, 1), (0, 0x4000, 0x9F), (0, 0x4002, 0xFD), (0, 0x4003, 3 << 3)]
        pcm = apu.render(short, 0.5, 44100)          # length index 3 = 2 half frames
        self.assertGreater(pcm[:400].std(), 0)
        self.assertEqual(pcm[4410:].std(), 0)
