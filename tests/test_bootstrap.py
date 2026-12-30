import unittest
from py65.devices.mpu6502 import MPU
from ba import bootstrap as bs, mesen
from asm import stub

ADDR = 0x10

def as_game_sees(frames):
    """The game's ReadJoypads rule: Select/Start held from the last frame are cleared."""
    mask, out = [0, 0], []
    for f in frames:
        seen = []
        for i, v in enumerate(f):
            if v & 0x30 & mask[i]:
                seen.append(v & 0xCF)
            else:
                mask[i] = v
                seen.append(v)
        out.append(tuple(seen))
    return out

def dump(frames, addr, n):
    end = 3450 + len(frames) + 30
    out = mesen.run("""
local ex=0
emu.addMemoryCallback(function() ex=ex+1 end, emu.callbackType.exec, 0x06FC, 0x06FC)
local before=0
emu.addEventCallback(function()
  if POLL==%d then before=ex end
  if POLL==%d then
    OUT:write(ex-before)
    for a=%d,%d do OUT:write(" ",r(a)) end
    finish()
  end
end, emu.eventType.endFrame)
""" % (end - 20, end, addr, addr + n - 1), bs.entry_frames() + frames + [bs.IDLE] * 60)
    v = [int(x) for x in out.split()]
    return v[0], bytes(v[1:])

class Planner(unittest.TestCase):
    def test_every_byte_value_under_the_games_button_mask(self):
        data = bytes(range(0xF0))
        mem = [0] * 65536
        cpu = MPU(memory=mem)
        for p1, p2 in as_game_sees(bs.plan_writes(data, 0x10)):
            mem[0x6FC:0x6FF] = [p1, p2, 0]
            cpu.pc, cpu.a, cpu.x, cpu.y = 0x6FC, 6, 0xFF, 0x0E
            cpu.step()
        self.assertEqual(bytes(mem[0x10:0x100]), data)

    def test_boot_frames_survive_the_button_mask(self):
        frames = stub.boot(bytes(1024), 0x300)
        self.assertEqual(as_game_sees(frames), frames)

class InGame(unittest.TestCase):
    def test_idle_keeps_executing(self):
        executed, _ = dump([bs.IDLE] * 2000, ADDR, 1)
        self.assertEqual(executed, 20)

    def test_marker(self):
        marker = bytes([0xDE, 0xAD, 0xBE, 0xEF])
        _, got = dump(bs.plan_writes(marker, ADDR), ADDR, 4)
        self.assertEqual(got, marker)
