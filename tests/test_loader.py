import tempfile, unittest
from pathlib import Path
from ba import bootstrap, mesen, stream
from asm import stub

def run_until_payload(payload, data, script_at_entry, frames_extra=200):
    frames = bootstrap.entry_frames() + stub.boot(payload, 0x300)
    with tempfile.NamedTemporaryFile(dir=mesen.TMP) as f:
        f.write(data); f.flush()
        script = (mesen.ROOT / "lua/play.lua").read_text() + script_at_entry
        return mesen.run(script, frames + [(0xCD, 0)] * frames_extra, env={"BA_STREAM": f.name})

DUMP = """
emu.addMemoryCallback(function()
  if done then return end done=true
  for a=0x300,0x6FF do OUT:write(string.char(r(a))) end finish()
end, emu.callbackType.exec, 0x300, 0x300)
"""

class Loader(unittest.TestCase):
    def test_payload_arrives(self):
        payload = bytes(range(256)) * 4
        out = run_until_payload(payload, stream.encode(payload), DUMP)
        self.assertEqual(out.encode("latin-1"), payload)

    def test_short_stream_fails_loudly(self):
        payload = bytes(range(256)) * 4
        with self.assertRaisesRegex(RuntimeError, "exit 3"):
            run_until_payload(payload, stream.encode(payload)[:100], DUMP)
