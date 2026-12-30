import subprocess, tempfile, unittest
from pathlib import Path
from ba import mesen, stream, video

class Rate(unittest.TestCase):
    def test_pictures_are_taken_at_the_consoles_rate(self):
        with tempfile.TemporaryDirectory(dir=mesen.TMP) as d:
            src = Path(d, "long.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=160x120:r=30:d=60",
                            str(src)], check=True)
            self.assertAlmostEqual(sum(1 for _ in video.frames_from(str(src))), 60 * stream.FPS / 2, delta=1)
