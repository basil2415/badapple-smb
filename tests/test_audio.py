import tempfile, unittest, wave
from pathlib import Path
import numpy as np
from ba import audio, mesen, run, stream, video

class Sound(unittest.TestCase):
    def test_tone(self):
        with tempfile.TemporaryDirectory(dir=mesen.TMP) as d:
            wav = str(Path(d, "tone.wav"))
            with wave.open(wav, "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
                t = np.arange(44100 * 2) / 44100
                w.writeframes((np.sin(2 * np.pi * 440 * t) * 20000).astype("<i2").tobytes())
            samples = audio.samples(wav, stream.source_times(60))
            blank = video.matcher().match(np.zeros((120, 160)))
            data = stream.movie([blank] * 60, samples)
            log = Path(d, "log")
            run.play(data, audio.LOG_HOOK % (log, 100), 130)
            times, values = audio.read_log(log)
        pcm = audio.resample(times, values, 44100)[4410:44100]
        spectrum = np.abs(np.fft.rfft((pcm - pcm.mean()) * np.hanning(len(pcm))))
        freq = np.argmax(spectrum) * 44100 / len(pcm)
        self.assertAlmostEqual(freq, 440, delta=5)
        self.assertGreaterEqual(stream.RATE, 8000)
