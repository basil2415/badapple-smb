import unittest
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
