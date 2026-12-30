"""Run a Lua script against the ROM in headless Mesen."""
import os, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TMP = Path(os.environ.get("BA_TMP", "/tmp/badapple"))
SWITCHES = [
    "--nes.ramPowerOnState=AllZeros", "--nes.randomizeCpuPpuAlignment=false",
    "--nes.autoConfigureInput=false", "--nes.port1.type=NesController",
    "--nes.port2.type=NesController",
]

def run(script, frames, env={}, timeout=110):
    """Return what the script wrote to OUT. `frames` is the movie input."""
    rom = os.environ.get("SMB_ROM")
    if not rom:
        raise RuntimeError("set SMB_ROM to your Super Mario Bros. (World).nes")
    with tempfile.TemporaryDirectory(dir=TMP) as d:
        lua, out = Path(d, "s.lua"), Path(d, "out")
        table = "M={" + ",".join("{%d,%d}" % f for f in frames) + "}\n"
        lua.write_text(table + (ROOT / "lua/common.lua").read_text() + script)
        home = str(TMP / "home")
        full = {**os.environ, **env, "BA_OUT": str(out), "HOME": home, "XDG_CONFIG_HOME": home,
                "LD_PRELOAD": " ".join(filter(None, ["/usr/lib/x86_64-linux-gnu/libstdc++.so.6", env.get("BA_PRELOAD")]))}
        cmd = [str(TMP / "mesen/Mesen"), "--testrunner", f"--timeout={timeout}", *SWITCHES, str(lua), rom]
        p = subprocess.run(cmd, env=full, capture_output=True, timeout=timeout + 30)
        if p.returncode != 0 or not out.exists():
            raise RuntimeError(f"Mesen exit {p.returncode}: {p.stdout[-1500:]!r} {p.stderr[-500:]!r}")
        return out.read_bytes().decode("latin-1")
