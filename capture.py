#!/usr/bin/env python3
"""capture.py [OUTDIR]: play the built input in headless Mesen and record OUTDIR/badapple.mp4.

The video has three parts: the game from power-on to the bug at normal speed, the code
injection at 4x, then Bad Apple. A strip under the screen shows the controller data.
"""
import os, struct, subprocess, sys, wave
from pathlib import Path
import numpy as np
from asm import player
from ba import apu, bootstrap, marker, mesen, overlay, stream
from ba.png import png_gray, window

last_pictures = []        # the recorded 160x120 Bad Apple windows, for checking
last_segments = (0, 0)    # video frames of game and of code injection
SPEED = 4
HANDOVER = bootstrap.ENTRY_LINES - 2      # last input poll before our code runs
MARKER = (768 - 29 * 4 - 16, 720 - 11 * 4 - 16, 29 * 4, 11 * 4)   # x, y, width, height
RATE = 44100
ENTRIES = 4 * (player.SAMPLES + player.VIDEO)        # controller reads per console frame

# Bad Apple's frame 0 starts at the player's first sound write; picture p is on screen from
# frame 2+2p. Mesen's screenshot lags one frame, so picture p is grabbed at k=4+2p.
HOOK = """
local G,F,S,A,W = %s
local function open(p) return assert(io.open(p,"wb")) end
G,F,S,A,W = open(G),open(F),open(S),open(A),open(W)
local function shot(f) local p=emu.takeScreenshot() f:write(string.pack("<I4I4",POLL,#p),p) end
local writes,k=0,0
emu.addMemoryCallback(function(a,v) if POS>0 then writes=writes+1 A:write(string.char(v)) end end,
  emu.callbackType.write, 0x4011, 0x4011)
emu.addMemoryCallback(function(a,v)
  if POLL<=%d then W:write(string.pack("<I8I2B",emu.getState()["cpu.cycleCount"],a,v)) end
end, emu.callbackType.write, 0x4000, 0x4017)
emu.addEventCallback(function()
  if writes==0 then
    if POLL<=%d then shot(G)
    elseif POLL%%%d==0 then shot(F) end
    return
  end
  if k>=4 and k%%2==0 then shot(S) end
  k=k+1
  if k==%d then G:close() F:close() S:close() A:close() W:close() OUT:write("ok") finish() end
end, emu.eventType.endFrame)
"""

def records(path):
    """[(poll, png)] as written by HOOK."""
    buf, out, i = path.read_bytes(), [], 0
    while i < len(buf):
        poll, size = struct.unpack_from("<II", buf, i)
        out.append((poll, buf[i + 8:i + 8 + size]))
        i += 8 + size
    return out

def playback_buttons(data, frame):
    """The first eight reads of a playback frame, as the two controllers' button bytes."""
    start = 4 * len(player.build()) + frame * ENTRIES
    reads = data[start:start + 16]          # the two ports alternate
    return [sum((b & 1) << (7 - i) for i, b in enumerate(reads[port::2])) for port in (0, 1)]

def sent_levels(data, n):
    """The sound values in the stream, in play order, for the frames that get recorded."""
    reads = data[4 * len(player.build()):]
    def byte(i):
        r = reads[4 * i:4 * i + 4]
        return (r[0] << 6 ^ r[1] << 4 ^ r[2] << 2 ^ r[3] ^ 0x40) & 0x7F
    per_frame = player.SAMPLES + player.VIDEO
    slots = list(range(player.VB_SAMPLES)) + [player.VB_SAMPLES + 2 * i for i in range(player.VIDEO)]
    slots += list(range(player.VB_SAMPLES + 2 * player.VIDEO, per_frame))
    return bytes(byte(f * per_frame + s) for f in range(2 * n + 2) for s in slots)

def check_in_step(out, n):
    """A lost or extra controller read shifts everything after it; fail instead of recording it."""
    sent = sent_levels((out / "stream.bin").read_bytes(), n)
    played = (out / "sound").read_bytes()[:len(sent)]
    if played != sent:
        at = next((i for i, (a, b) in enumerate(zip(sent, played)) if a != b), len(played))
        raise RuntimeError(f"playback out of step with the stream from sound sample {at}")

def soundtrack(out, game, fast, n):
    """Game music (synthesised from its sound chip writes), silence at 4x, then Bad Apple."""
    fps = stream.FPS
    log = np.fromfile(out / "apu", np.dtype([("cycle", "<u8"), ("addr", "<u2"), ("value", "u1")]))
    music = apu.render(log.tolist(), game / fps, RATE)
    music -= np.convolve(music, np.ones(2000, np.float32) / 2000, mode="same")   # remove the offset
    levels = np.frombuffer((out / "sound").read_bytes(), np.uint8)
    levels = levels[2 * player.SAMPLES:]   # two frames of silence cover the picture delay
    times = np.array(stream.source_times(n))
    t = np.arange(int(n / (fps / 2) * RATE)) / RATE   # pictures are 30 a second
    held = np.clip(np.searchsorted(times, t, side="right") - 1, 0, None)
    apple = (levels[held].astype(np.float32) - 64) * 500
    pcm = np.concatenate([music * 70000, np.zeros(int(fast / fps * RATE), np.float32), apple])
    with wave.open(str(out / "sound.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(np.clip(pcm, -32767, 32767).astype("<i2").tobytes())

def capture(outdir=None, timeout=3000):
    global last_segments
    out = Path(outdir or mesen.TMP / "out")
    n = int((out / "pictures").read_text())
    raw = (out / "movie.bin").read_bytes()
    frames = list(zip(raw[::2], raw[1::2]))
    names = ",".join('"%s"' % (out / name) for name in ("game", "fast", "shots", "sound", "apu"))
    lua = (mesen.ROOT / "lua/play.lua").read_text() + HOOK % (names, HANDOVER, HANDOVER, SPEED, 2 * n + 3)
    mesen.run(lua, frames, env={"BA_STREAM": str(out / "stream.bin")}, timeout=timeout)

    game, fast, shots = (records(out / name) for name in ("game", "fast", "shots"))
    if len(shots) != n:
        raise RuntimeError(f"recorded {len(shots)} pictures, expected {n}")
    check_in_step(out, n)
    last_segments = (len(game), len(fast))
    last_pictures[:] = [window(png_gray(p)) for _, p in shots] if n <= 300 else []
    soundtrack(out, len(game), len(fast), n)

    data = (out / "stream.bin").read_bytes()
    pressed = [frames[poll + 1] for poll, _ in game + fast]
    pressed += [b for p in range(n) for b in [playback_buttons(data, 2 + 2 * p)] * 2]
    (out / "strip.rgb").write_bytes(b"".join(overlay.strip(*b).tobytes() for b in pressed))
    (out / "marker.pgm").write_bytes(marker.pgm())

    mp4 = out / "badapple.mp4"
    graph = (f"[0:v]scale=768:720:flags=neighbor[screen];"
             f"[screen][3:v]overlay={MARKER[0]}:{MARKER[1]}:"
             f"enable='between(n,{len(game)},{len(game) + len(fast) - 1})'[marked];"
             f"[1:v]scale=768:120:flags=neighbor[pads];[marked][pads]vstack,format=yuv420p[v]")
    fps = str(stream.FPS)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", fps, "-i", "-",
                    "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{overlay.W}x{overlay.H}", "-framerate", fps,
                    "-i", str(out / "strip.rgb"), "-i", str(out / "sound.wav"), "-i", str(out / "marker.pgm"),
                    "-filter_complex", graph, "-map", "[v]", "-map", "2:a",
                    "-c:v", "libx264", "-crf", "18", "-c:a", "aac", "-b:a", "160k", str(mp4)],
                   input=b"".join(p for _, p in game + fast + [s for s in shots for _ in range(2)]), check=True)
    (out / "strip.rgb").unlink()
    return mp4

if __name__ == "__main__":
    print(capture(*sys.argv[1:2]))
