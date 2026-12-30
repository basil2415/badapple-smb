import unittest
from asm.asm6502 import assemble

class Asm(unittest.TestCase):
    def test_branch_out_of_range_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "branch"):
            assemble("top:\n" + "NOP\n" * 200 + "BNE {top}\n", 0x300)
