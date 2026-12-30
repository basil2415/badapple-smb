import unittest
from ba import movie, mesen

class Entry(unittest.TestCase):
    def test_public_movie_reaches_ending(self):
        frames = movie.load("third_party/mario-3416.fm2")
        out = mesen.run("""
emu.addEventCallback(function()
  if POLL==4900 then OUT:write(r(0x770)," ",r(0x75F)) finish() end
end, emu.eventType.endFrame)
""", frames)
        self.assertEqual(out.split(), ["2", "7"])
