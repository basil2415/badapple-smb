#!/usr/bin/env python3
"""replay.py [OUTDIR]: play the built input live in the Mesen window. Run build.py first."""
import os, sys
from pathlib import Path
from ba import mesen

out = Path(sys.argv[1] if len(sys.argv) > 1 else mesen.TMP / "out").resolve()
rom = os.environ.get("SMB_ROM") or sys.exit("set SMB_ROM to your Super Mario Bros. (World).nes")
raw = (out / "movie.bin").read_bytes()
table = "M={" + ",".join("{%d,%d}" % f for f in zip(raw[::2], raw[1::2])) + "}\n"
script = out / "replay.lua"
script.write_text(table + "".join((mesen.ROOT / "lua" / n).read_text() for n in ("common.lua", "play.lua")))
home = str(mesen.TMP / "home")
os.environ.update(HOME=home, XDG_CONFIG_HOME=home, BA_OUT=str(out / "replay.out"),
                  BA_STREAM=str(out / "stream.bin"),
                  LD_PRELOAD="/usr/lib/x86_64-linux-gnu/libstdc++.so.6")
exe = str(mesen.TMP / "mesen/Mesen")
os.execv(exe, [exe, *mesen.SWITCHES, rom, str(script)])
