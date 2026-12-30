"""Run the player in Mesen on a given stream and collect what reaches the screen."""
import tempfile, struct
from pathlib import Path
import numpy as np
from ba import mesen, run
from ba.png import png_gray, window   # noqa: F401 (used by the tests)

SHOT_HOOK = """
local S=io.open("%s","wb")
local n,first=0,nil
emu.addEventCallback(function()
  if POS==0 then return end
  first=first or POLL
  local k=POLL-first
  if k>=%d and k<%d then local p=emu.takeScreenshot() S:write(string.pack("<I4",#p),p) end
  if k==%d then S:close() OUT:write("ok") finish() end
end, emu.eventType.endFrame)
"""

def screenshots(data, first, last, frames):
    """Gray screenshots for console frames first..last-1 after playback starts."""
    with tempfile.TemporaryDirectory(dir=mesen.TMP) as d:
        shots = Path(d, "shots")
        run.play(data, SHOT_HOOK % (shots, first, last, last), frames)
        buf, out = shots.read_bytes(), []
        while buf:
            n = struct.unpack("<I", buf[:4])[0]
            out.append(png_gray(buf[4:4 + n]))
            buf = buf[4 + n:]
        return out
