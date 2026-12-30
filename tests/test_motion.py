import unittest
import numpy as np
from ba import stream, video
from tests import screen

def numbered(n):
    """White bar on row (n % 15), column block (n // 15), tile aligned."""
    img = np.zeros((120, 160))
    img[(n % 15) * 8:(n % 15) * 8 + 8, (n // 15) * 16:(n // 15) * 16 + 16] = 255
    return img

class Motion(unittest.TestCase):
    def test_60_frames_in_order(self):
        m = video.matcher()
        data = stream.movie([m.match(numbered(n)) for n in range(70)], bytes(stream.samples_needed(70)))
        shots = [screen.window(s) for s in screen.screenshots(data, 0, 135, 150)]
        seen = []
        for s in shots:
            errors = [np.abs(s - numbered(n)).mean() for n in range(60)]
            seen.append(int(np.argmin(errors)) if min(errors) < 3 else None)
        start = next(i for i, v in enumerate(seen) if v == 1) - 2
        self.assertEqual(seen[start:start + 120], [n for n in range(60) for _ in range(2)])
