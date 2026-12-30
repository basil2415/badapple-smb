"""7-bit samples for the DMC output level, and rebuilding sound from what was written."""
import subprocess
import numpy as np

# Logs every write to $4011 with its CPU cycle; stops after %d frames of playback.
LOG_HOOK = """
local L=io.open("%s","wb")
local first
emu.addMemoryCallback(function(a,v) if POS>0 then L:write(string.pack("<I8B",emu.getState()["cpu.cycleCount"],v)) end end,
  emu.callbackType.write, 0x4011, 0x4011)
emu.addEventCallback(function()
  if POS==0 then return end
  first=first or POLL
  if POLL-first==%d then L:close() OUT:write("ok") finish() end
end, emu.eventType.endFrame)
"""
CPU_HZ = 1789772.7

def samples(path, times, rate=15625):
    """The audio of `path` at each of `times` (seconds), as bytes 0..127 centred on 64.

    Decoding at about the playback rate low-passes it first.
    """
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(rate),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    pcm = np.frombuffer(raw, "<i2").astype(np.float32)
    pcm = np.interp(times, np.arange(len(pcm)) / rate, pcm, right=0)
    return np.clip(np.round(pcm / 516) + 64, 0, 127).astype(np.uint8).tobytes()

def read_log(path):
    log = np.fromfile(path, np.dtype([("cycle", "<u8"), ("value", "u1")]))
    return (log["cycle"] - log["cycle"][0]) / CPU_HZ, log["value"]

def resample(times, values, rate):
    """Hold each written level until the next write."""
    t = np.arange(int(times[-1] * rate)) / rate
    return values[np.searchsorted(times, t, side="right") - 1].astype(np.float32)
