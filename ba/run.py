"""Boot the player through the bug and feed it a stream."""
import tempfile
from asm import player, stub
from . import bootstrap, mesen, stream

def input_frames(extra):
    """Movie input: the public run, then our bootstrap, then `extra` ignored frames."""
    return bootstrap.entry_frames() + stub.boot(player.build(), player.ORG) + [bootstrap.IDLE] * extra

def play(data, script, frames, timeout=300):
    """`data` is what the player reads; the player program itself is sent first."""
    data = stream.encode(player.build()) + data
    with tempfile.NamedTemporaryFile(dir=mesen.TMP) as f:
        f.write(data)
        f.flush()
        lua = (mesen.ROOT / "lua/play.lua").read_text() + script
        return mesen.run(lua, input_frames(frames), env={"BA_STREAM": f.name}, timeout=timeout)
