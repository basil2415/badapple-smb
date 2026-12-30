"""The streaming player. One pass of `frame` lasts exactly one video frame.

Every frame, in order:
  vblank:  copy 8 rows of 20 tiles from zero page to the hidden name table (16 audio samples)
  picture: read the next 8 rows into zero page, one byte per audio sample, then audio only
A picture is 15 rows: half A (rows 0-7), then half B (rows 8-14 and one black row).
Pictures swap after half B, so video runs at 30 fps.
"""
from functools import lru_cache
from py65.devices.mpu6502 import MPU
from .asm6502 import assemble, assemble_labels, READ_BYTE

ORG = 0x0300
VIDEO = 160                  # tile bytes read per frame
VB_SAMPLES = 16
PLAIN = 84                   # audio-only slots after the video ones
SAMPLES = VB_SAMPLES + VIDEO + PLAIN
SLOT = 113                   # cycles between samples in the picture area (~15.7 kHz)
COLOURS = (0x0F, 0x00, 0x10, 0x30)   # black, dark grey, light grey, white
BLANK = 0x24                 # solid colour-0 tile in the game's background table
PHASE = 0xA0
ROWS = 0xA1
BG_TABLE = 0x10              # $2000 bit 4: background tiles from $1000

SAMPLE = READ_BYTE + "STA $4011\n"

def delay(n):
    """Instructions that take exactly n cycles (n >= 2) and change only flags and Y."""
    out = []
    if n > 40:
        k = min((n - 2) // 5, 255)
        if n - (5 * k + 1) == 1:
            k -= 1
        label = f"wait{delay.count}"
        delay.count += 1
        out += [f"LDY #${k:02X}", f"{label}:", "DEY", f"BNE {{{label}}}"]
        n -= 5 * k + 1
    while n:
        if n == 3 or n % 2:
            out.append("BIT $00")
            n -= 3
        else:
            out.append("NOP")
            n -= 2
    return "\n".join(out) + "\n"

def _rows():
    """$2006 values for the 4 phases, 8 rows each, and the name table to show."""
    hi, lo, show = [], [], []
    for half, table, shown in ((1, 0, 0), (0, 1, 0), (1, 1, 1), (0, 0, 1)):
        for row in range(8):
            addr = 0x2000 + table * 0x400 + (7 + half * 8 + row) * 32 + 6
            hi.append(addr >> 8)
            lo.append(addr & 0xFF)
        show.append(BG_TABLE | shown)
    return hi, lo, show

def _source(tail):
    delay.count = 0
    data = lambda name, values: name + ":\n.byte " + ",".join("$%02X" % v for v in values) + "\n"
    hi, lo, show = _rows()
    half_row = lambda first: "".join(f"LDA ${first + i:02X},X\nSTA $2007\n" for i in range(10))
    return f"""
    LDA #$00
    STA $4015
    STA {{PHASE}}
    LDX #$9F
    LDA #${BLANK:02X}
    fill:
    STA $00,X
    DEX
    CPX #$FF
    BNE {{fill}}
    BIT $2002
    w1:
    BIT $2002
    BPL {{w1}}
    LDA #$3F          ; all 8 palettes get the same four greys
    STA $2006
    LDA #$00
    STA $2006
    LDX #$00
    pal:
    TXA
    AND #$03
    TAY
    LDA {{colours}},Y
    STA $2007
    INX
    CPX #$20
    BNE {{pal}}
    LDA #$20          ; blank both name tables
    STA $2006
    LDA #$00
    STA $2006
    LDA #${BLANK:02X}
    LDY #$08
    LDX #$00
    clear:
    STA $2007
    INX
    BNE {{clear}}
    DEY
    BNE {{clear}}
    BIT $2002
    w2:
    BIT $2002
    BPL {{w2}}
    LDA #${BG_TABLE:02X}
    STA $2000
    LDA #$00
    STA $2005
    STA $2005
    LDA #$0A
    STA $2001
    BIT $2002
    w3:
    BIT $2002
    BPL {{w3}}

    frame:
    LDA {{PHASE}}
    ASL
    ASL
    ASL
    TAY
    LDX #$00
    LDA #$08
    STA {{ROWS}}
    row:
    LDA {{hi}},Y
    STA $2006
    LDA {{lo}},Y
    STA $2006
    {SAMPLE}
    {half_row(0)}
    {SAMPLE}
    {half_row(10)}
    TXA
    CLC
    ADC #$14
    TAX
    INY
    DEC {{ROWS}}
    BEQ {{flip}}
    JMP {{row}}
    flip:
    LDY {{PHASE}}
    LDA {{show}},Y
    STA $2000
    LDA #$00
    STA $2005
    STA $2005

    LDX #$00
    video:
    {SAMPLE}
    {READ_BYTE}
    STA $00,X
    {delay(SLOT - 71)}
    INX
    CPX #${VIDEO:02X}
    BNE {{video}}
    LDX #${PLAIN:02X}
    plain:
    {SAMPLE}
    {delay(SLOT - 37)}
    DEX
    BNE {{plain}}
    {delay(tail)}
    LDA {{PHASE}}
    LSR
    BCS {{odd}}      ; 1 cycle longer on odd phases: frames average 29780.5
    odd:
    INC {{PHASE}}
    LDA {{PHASE}}
    AND #$03
    STA {{PHASE}}
    JMP {{frame}}

    {data("hi", hi)}
    {data("lo", lo)}
    {data("show", show)}
    {data("colours", COLOURS)}
    """.replace("{PHASE}", f"${PHASE:02X}").replace("{ROWS}", f"${ROWS:02X}")

class _Idle(list):
    def __getitem__(self, a):
        return 0x80 if a == 0x2002 else super().__getitem__(a)

def _frame_lengths(code, frame):
    mem = _Idle([0] * 65536)
    mem[ORG:ORG + len(code)] = list(code)
    cpu, starts = MPU(memory=mem, pc=ORG), []
    while len(starts) < 3:
        if cpu.pc == frame:
            starts.append(cpu.processorCycles)
        cpu.step()
    return starts[1] - starts[0], starts[2] - starts[1]

@lru_cache
def _build():
    """Assemble with a provisional tail, measure, then pad the frame to length."""
    tail = 60
    for _ in range(2):
        code, labels = assemble_labels(_source(tail), ORG)
        even, odd = _frame_lengths(code, labels["frame"])
        if (even, odd) == (29780, 29781):
            return code + bytes(-len(code) % 256), labels
        tail += 29780 - even
    raise RuntimeError(f"cannot time the frame: {even}, {odd}")

FRAME_CYCLES = 29780.5

@lru_cache
def _sample_offsets():
    """Cycle of each $4011 write, counted from the start of its frame."""
    code, labels = _build()
    mem = _Idle([0] * 65536)
    mem[ORG:ORG + len(code)] = list(code)
    cpu, offsets, start = MPU(memory=mem, pc=ORG), [], None
    while len(offsets) < SAMPLES:
        if cpu.pc == labels["frame"]:
            start = cpu.processorCycles
        writes = start is not None and mem[cpu.pc] == 0x8D and mem[cpu.pc + 1] == 0x11 and mem[cpu.pc + 2] == 0x40
        if writes:
            offsets.append(cpu.processorCycles - start)
        cpu.step()
    return tuple(offsets)

def sample_cycles(frames):
    """Cycle of every sound write over `frames` frames, counted from the first frame's start."""
    offsets = _sample_offsets()
    return [round(f * FRAME_CYCLES + o) for f in range(frames) for o in offsets]

def build():
    return _build()[0]

def frame_address():
    return _build()[1]["frame"]
