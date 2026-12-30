#!/usr/bin/env python3
"""record.py [OUTDIR]: play the run in headless Mesen and record the emulator's own sound.

Run build.py and capture.py first. Writes OUTDIR/mesen.wav. Nothing is shown or played: Mesen's
sound recorder, switched on by recorder.c, writes what the emulator produces, so a busy machine
cannot put stalls in it. Needs gcc.
"""
import os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ba import mesen
import capture

LUA = """
local W = "%s"
local function ask(flag, answer)
  io.open(W .. "." .. flag, "w"):close()
  local t = os.time()
  repeat
    local f = io.open(W .. "." .. answer)
    if f then f:close() return end
  until os.time() - t > 20
  error("no answer from the recorder")
end
local S = assert(io.open("%s", "wb"))
local writes, k = 0, 0
emu.addMemoryCallback(function(a, v) if POS > 0 then writes = writes + 1 S:write(string.char(v)) end end,
  emu.callbackType.write, 0x4011, 0x4011)
local recording = false
emu.addEventCallback(function()
  if not recording then recording = true ask("go", "started") end
end, emu.eventType.startFrame)
emu.addEventCallback(function()
  if writes == 0 then return end
  k = k + 1
  if k == %d then S:close() ask("stop", "stopped") OUT:write("ok") finish() end
end, emu.eventType.endFrame)
"""

def record(outdir=None):
    out = Path(outdir or mesen.TMP / "out").resolve()
    n = int((out / "pictures").read_text())
    raw = (out / "movie.bin").read_bytes()
    wav, sound, stream, lib = out / "mesen.wav", out / "mesen.sound", out / "record.stream", out / "recorder.so"
    subprocess.run(["gcc", "-shared", "-fPIC", "-O2", "-o", str(lib), str(Path(__file__).with_name("recorder.c")),
                    "-ldl", "-lpthread"], check=True)
    for flag in ("go", "started", "stop", "stopped"):
        Path(f"{wav}.{flag}").unlink(missing_ok=True)
    # silence after the last picture, so the sound finishes before the stream runs out
    stream.write_bytes((out / "stream.bin").read_bytes() + bytes(4 * 60 * 2000))
    mesen.run((mesen.ROOT / "lua/play.lua").read_text() + LUA % (wav, sound, 2 * n + 30),
              list(zip(raw[::2], raw[1::2])), timeout=900,
              env={"BA_STREAM": str(stream), "BA_WAVE": str(wav), "BA_PRELOAD": str(lib)})
    sent = capture.sent_levels((out / "stream.bin").read_bytes(), n)
    if sound.read_bytes()[:len(sent)] != sent:
        raise RuntimeError("playback fell out of step with the stream")
    stream.unlink()
    return wav

if __name__ == "__main__":
    print(record(*sys.argv[1:2]))
