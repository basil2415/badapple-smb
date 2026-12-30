"""The zero-page program built one frame at a time: stop the game, load pages, jump."""
from ba import bootstrap
from .asm6502 import assemble, READ_BYTE

AT = 0x10

def code(target, pages):
    return assemble(f"""
    SEI
    LDA #$00
    STA $2000      ; NMI off: the game never runs again
    STA $2001      ; screen off
    TAX
    LDY #${pages:02X}
    loop:
    {READ_BYTE}
    store:
    STA ${target:04X},X
    INX
    BNE {{loop}}
    INC {{store+2}}
    DEY
    BNE {{loop}}
    JMP ${target:04X}
    """, AT)

def boot(payload, at):
    """Frames that load `payload` to `at` and run it. The payload itself comes from the stream."""
    assert len(payload) % 256 == 0
    writes = bootstrap.plan_writes(code(at, len(payload) // 256), AT)
    return bootstrap.unmasked(writes + [bootstrap.jump(AT)])
