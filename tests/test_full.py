import re, subprocess, tempfile, unittest
from pathlib import Path
import numpy as np
import build, capture
from ba import mesen, stream, video

def probe(path):
    text = subprocess.run(["ffmpeg", "-i", str(path)], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", text).groups()
    return int(h) * 3600 + int(m) * 60 + float(s), "Video:" in text, "Audio:" in text

def frame_at(path, seconds):
    """One gray frame of the finished video: the 768x720 game above the 768x120 controller strip."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(seconds), "-i", str(path), "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(840, 768)

def loudness(path, start, seconds):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(seconds), "-i", str(path),
                          "-ac", "1", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<i2").astype(float).std()

def lit_pixels(frame):
    """Pixels in the controller strip with the grey value of a pressed button."""
    strip = frame[720:].astype(int)
    return int(((strip > 110) & (strip < 150)).sum())

def clip(path):
    """4 s: a white block that moves one tile every third of a second, plus a tone."""
    subprocess.run(["ffmpeg", "-v", "error", "-y",
        "-f", "lavfi", "-i", "color=black:s=160x120:r=30:d=4",
        "-f", "lavfi", "-i", "color=white:s=8x8:r=30:d=4",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
        "-filter_complex", "[0][1]overlay=x='8*floor(n/10)':y=56", "-map", "2:a",
        "-pix_fmt", "yuv420p", "-qp", "0", str(path)], check=True)

class Full(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory(dir=mesen.TMP)
        cls.src, cls.out = Path(cls.dir.name, "src.mp4"), Path(cls.dir.name, "out")
        clip(cls.src)
        build.build(cls.src, cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def test_full_length_in_sync(self):
        mp4 = capture.capture(self.out)
        seconds, has_video, has_audio = probe(mp4)
        self.assertTrue(has_video and has_audio)
        info = subprocess.run(["ffmpeg", "-i", str(mp4)], capture_output=True, text=True).stderr
        self.assertAlmostEqual(float(re.search(r"([\d.]+) fps", info)[1]), 60.1, delta=.05)
        self.assertGreater(capture.last_segments[0], 3400)        # every game frame up to the bug
        game, fast = (n / stream.FPS for n in capture.last_segments)
        self.assertAlmostEqual(game, 57.4, delta=1)          # power-on to the bug, at normal speed
        self.assertTrue(1 < fast < 4, fast)                  # the code injection, at 4x
        self.assertAlmostEqual(seconds, game + fast + probe(self.src)[0], delta=1)

        x, y, w, h = capture.MARKER
        marked = lambda t: (frame_at(mp4, t)[y:y + h, x:x + w] > 200).sum()
        self.assertGreater(marked(game + fast / 2), 200)
        self.assertLess(marked(2), 20)
        self.assertLess(marked(seconds - 1), 20)

        self.assertGreater(frame_at(mp4, 5)[:720].mean(), 60)     # World 1-1 on screen
        self.assertEqual(lit_pixels(frame_at(mp4, 1.5)), 0)       # nothing pressed yet
        self.assertGreater(lit_pixels(frame_at(mp4, 10)), 100)    # running right
        self.assertGreater(loudness(mp4, 5, 10), 500)             # the game's music
        shots = capture.last_pictures
        wrong = [n for n, src in enumerate(video.frames_from(str(self.src)))
                 if (np.abs(shots[n] - np.asarray(src, float)) > 100).sum() > 16]
        self.assertEqual(wrong, [])

    def test_lost_read_fails(self):
        stream_file = self.out / "stream.bin"
        whole = stream_file.read_bytes()
        cut = len(whole) // 2
        stream_file.write_bytes(whole[:cut] + whole[cut + 1:] + b"\0")
        try:
            with self.assertRaisesRegex(RuntimeError, "out of step"):
                capture.capture(self.out)
        finally:
            stream_file.write_bytes(whole)

    def test_underrun_fails(self):
        stream = self.out / "stream.bin"
        whole = stream.read_bytes()
        stream.write_bytes(whole[:len(whole) // 2])
        try:
            with self.assertRaisesRegex(RuntimeError, "exit 3"):
                capture.capture(self.out)
        finally:
            stream.write_bytes(whole)
