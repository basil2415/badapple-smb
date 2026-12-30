"""Two-pass assembler with labels on top of py65. A label line ends with ':'."""
import re
from py65.assembler import Assembler
from py65.devices.mpu6502 import MPU

BRANCHES = {"BCC", "BCS", "BEQ", "BNE", "BMI", "BPL", "BVC", "BVS"}

def assemble(source, org):
    return assemble_labels(source, org)[0]

def assemble_labels(source, org):
    asm = Assembler(MPU())
    labels = {}
    lines = [l.split(";")[0].strip() for l in source.splitlines()]
    for final in (False, True):
        pc, out = org, bytearray()
        for line in filter(None, lines):
            if line.endswith(":"):
                labels[line[:-1]] = pc
                continue
            if line.startswith(".byte"):
                code = [int(x.strip().lstrip("$"), 16) for x in line[5:].split(",")]
            else:
                def value(m):
                    name, plus = m.group(1), int(m.group(2) or 0)
                    return "$%04X" % (labels.get(name, pc) + plus) if (final or name in labels) else "$%04X" % pc
                code = asm.assemble(re.sub(r"\{(\w+)(?:\+(\d+))?\}", value, line), pc)
            if final and line[:3] in BRANCHES:
                target = int(re.search(r"\$([0-9A-Fa-f]+)", re.sub(r"\{(\w+)\}", lambda m: "$%04X" % labels[m.group(1)], line)).group(1), 16)
                if not -128 <= target - (pc + 2) <= 127:
                    raise ValueError(f"branch out of range: {line}")
            out += bytes(code)
            pc += len(code)
    return bytes(out), labels

# Four controller reads into one byte in A: 28 cycles. See ba/stream.py.
READ_BYTE = """
LDA $4016
ASL
ASL
EOR $4017
ASL
ASL
EOR $4016
ASL
ASL
EOR $4017
"""
