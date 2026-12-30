import unittest
import numpy as np
from ba import stream, video
from tests import screen

def still(img):
    m = video.matcher()
    return m, m.match(img)

class Picture(unittest.TestCase):
    def test_solid_and_split(self):
        for name, img in [("black", np.zeros((120, 160))), ("white", np.full((120, 160), 255.0)),
                          ("split", np.where(np.arange(160) < 80, 0.0, 255.0) * np.ones((120, 1)))]:
            m, tiles = still(img)
            self.assertLess(np.abs(m.render(tiles) - img).mean(), 1.0, name)

    def test_screen_matches_half_and_half(self):
        img = np.where(np.arange(160) < 80, 0.0, 255.0) * np.ones((120, 1))
        m, tiles = still(img)
        data = stream.movie([tiles] * 12, bytes(stream.samples_needed(12)))
        shot = screen.window(screen.screenshots(data, 16, 17, 30)[0])
        self.assertGreater((np.abs(shot - img) < 40).mean(), 0.98)
