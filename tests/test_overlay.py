import unittest
import capture
from asm import player
from ba import overlay

class Overlay(unittest.TestCase):
    def test_only_pressed_buttons_light_up(self):
        for bit in range(8):
            strip = overlay.strip(1 << bit, 0)
            for port in (0, 1):
                for other in range(8):
                    x, y = overlay.centre(port, other)
                    lit = tuple(strip[y, x]) == overlay.LIT
                    self.assertEqual(lit, port == 0 and other == bit, (bit, port, other))

class PlaybackButtons(unittest.TestCase):
    def test_each_controller_gets_eight_reads(self):
        data = bytes(4 * len(player.build())) + bytes([1]) * 64
        self.assertEqual(capture.playback_buttons(data, 0), [0xFF, 0xFF])
