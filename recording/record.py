"""One-off used for the published video: play the run aloud in a Mesen window and record it (run build.py and capture.py first)."""
import os, subprocess, sys, time, wave
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ba import mesen
import capture
g, out = Path("/tmp/badapple/gui"), Path("/tmp/badapple/out")
raw = (out / "movie.bin").read_bytes()
n = int((out / "pictures").read_text())
g.mkdir(parents=True, exist_ok=True)
table = "M={" + ",".join("{%d,%d}" % f for f in zip(raw[::2], raw[1::2])) + "}\n"
script = table + (mesen.ROOT / "lua/common.lua").read_text() + (mesen.ROOT / "lua/play.lua").read_text() + '''
local S=assert(io.open("%s","wb"))
local writes,k=0,0
emu.addMemoryCallback(function(a,v) if POS>0 then writes=writes+1 S:write(string.char(v)) end end, emu.callbackType.write, 0x4011, 0x4011)
emu.addEventCallback(function()
  if writes==0 then return end
  k=k+1
  if k==%d then S:close() OUT:write("ok") finish() end
end, emu.eventType.endFrame)
''' % (g / "sound", 2 * n + 30)
# the stream has two spare black pictures; play silence past them while the sound drains
(g / "stream.bin").write_bytes((out / "stream.bin").read_bytes() + bytes(4 * 60 * 2000))
(g / "record.lua").write_text(script)
(g / "rec.out").unlink(missing_ok=True)
sink = subprocess.Popen(["pw-cli", "-m", "create-node", "adapter",
    "{ factory.name=support.null-audio-sink node.name=ba_rec media.class=Audio/Sink audio.position=[MONO] }"],
    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
rec = subprocess.Popen(["pw-record", "--target", "ba_rec", "-P", "{ stream.capture.sink=true }", "--rate", "48000", "--channels", "1", str(g / "full.wav")])
env = {**os.environ, "HOME": str(g / "home"), "XDG_CONFIG_HOME": str(g / "home"), "BA_OUT": str(g / "rec.out"),
       "BA_STREAM": str(g / "stream.bin"), "LD_PRELOAD": "/usr/lib/x86_64-linux-gnu/libstdc++.so.6",
       "PULSE_SINK": "ba_rec", "PIPEWIRE_NODE": "ba_rec"}
emu = subprocess.Popen([str(mesen.TMP / "mesen/Mesen"), *mesen.SWITCHES, "--audio.enableAudio=true", os.environ["SMB_ROM"], str(g / "record.lua")],
                       env=env, stdout=open(g / "mesen.log", "w"), stderr=subprocess.STDOUT)
def hear():
    """Also send Mesen to the speakers, so the run can be listened to while it is recorded."""
    for _ in range(100):
        r = [subprocess.run(["pw-link", "Mesen:output_MONO", "alsa_output.pci-0000_00_1f.3.analog-stereo:playback_" + c],
                            capture_output=True).returncode for c in ("FL", "FR")]
        if r == [0, 0]:
            return print("speakers connected", flush=True)
        time.sleep(0.1)
    print("speakers NOT connected", flush=True)
hear()
t = time.time()
done = lambda: (g / "rec.out").exists() and (g / "rec.out").stat().st_size > 0
try:
    while time.time() - t < 900 and emu.poll() is None and not done():
        for c in ("FL", "FR"):
            subprocess.run(["pw-link", "Mesen:output_MONO", "alsa_output.pci-0000_00_1f.3.analog-stereo:playback_" + c], capture_output=True)
        time.sleep(1)
    time.sleep(1)
finally:
    emu.kill(); emu.wait(20); rec.send_signal(2); rec.wait(20); sink.kill()
print("done", done(), "elapsed", round(time.time() - t))
sent = capture.sent_levels((out / "stream.bin").read_bytes(), n)
played = (g / "sound").read_bytes()[:len(sent)]
print("in step:", played == sent, len(played), len(sent))
with wave.open(str(g / "full.wav")) as w:
    a = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float)
print("seconds", len(a) / 48000, "rms", a.std(), "peak", np.abs(a).max())
