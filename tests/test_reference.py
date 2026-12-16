import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from assembler import assemble, encode  # noqa: E402
from reference_model import SoCModel  # noqa: E402


def model(name, tick_div=128):
    return SoCModel(ROOT / 'build' / f'{name}.rom.hex',
                    ROOT / 'build' / f'{name}.ram.hex', tick_div=tick_div)


class IntegrationTests(unittest.TestCase):
    def test_instruction_encoding_reference(self):
        self.assertEqual(encode('ADD', ['R3', 'R1', 'R2'], {}), 0x0650)
        self.assertEqual(encode('ADDI', ['R1', 'R1', '-1'], {}), 0x727F)
        self.assertEqual(encode('COLLISION_CHK', ['R5', 'R3', 'R4'], {}), 0xEAE0)
        self.assertEqual(encode('JMP', ['12'], {}), 0xC00C)
        rom, _, _, _ = assemble(ROOT / 'asm' / 'sort.asm')
        self.assertEqual(rom[0], 0x7209)
        self.assertEqual(rom[5], 0xBA01)
        self.assertEqual(rom[15], 0xD000)

    def test_sort(self):
        p = model('sort')
        p.run(3000)
        self.assertTrue(p.halted)
        self.assertEqual(p.ram[:10], [0, 5, 7, 12, 16, 23, 37, 45, 68, 91])

    def test_full_isa(self):
        p = model('isa_test')
        p.run(2000)
        self.assertTrue(p.halted)
        self.assertEqual(p.ram[20], 18)
        self.assertEqual(p.ram[21], 1)
        self.assertEqual(p.ram[22], 0)

    def test_elevator_internal_and_external_calls(self):
        p = model('elevator', tick_div=240)
        p.inject(1 << 10)  # hall button for floor 2
        p.run(6000, stop=lambda x: (x.lift & 0xB) == 0xA)
        self.assertEqual(p.lift & 3, 2)
        self.assertTrue(p.lift & 8, 'floor 2 must open its door')
        self.assertEqual(p.ram[1] & 4, 0, 'floor 2 request must be dequeued')
        p.inject(1 << 5)  # internal button for floor 1
        p.run(9000, stop=lambda x: (x.lift & 0xB) == 0x9)
        self.assertEqual(p.lift & 3, 1)
        self.assertTrue(p.lift & 8)
        self.assertEqual(p.ram[1] & 2, 0)
        self.assertEqual(p.pending, 0)

    def test_pong_input_matrix_and_scoring(self):
        p = model('pong', tick_div=500)
        p.run(7000)
        self.assertTrue(any(p.matrix), 'LED frame never drawn')
        old_p1 = p.ram[0]
        old_p2 = p.ram[1]
        p.inject(1 | 8)  # P1 up, P2 down
        p.run(180)
        self.assertEqual(p.ram[0], old_p1 - 1)
        self.assertEqual(p.ram[1], old_p2 + 1)
        self.assertEqual(p.pending, 0)
        p.run(60000)
        self.assertTrue(sum(p.score) > 0, 'Expected autonomous rally to produce a goal')
        self.assertTrue(all(1 <= p.ram[i] <= 6 for i in (0, 1)))
        self.assertTrue(all(0 <= v <= 255 for v in p.matrix))

    def test_elevator_multiple_concurrent_requests(self):
        p = model('elevator', tick_div=220)
        p.inject((1 << 8) | (1 << 11) | (1 << 6))
        serviced = set()
        for _ in range(13000):
            p.step()
            if p.lift & 8:
                serviced.add(p.lift & 3)
            if serviced >= {0, 2, 3}:
                break
        self.assertEqual(serviced, {0, 2, 3})
        self.assertEqual(p.pending, 0)
        self.assertEqual(p.ram[1] & 15, 0)

    def test_firmware_binary_hex_consistency(self):
        for name in ('sort', 'isa_test', 'elevator', 'pong'):
            prefix = ROOT / 'build' / name
            hexadecimal = [int(x, 16) for x in (prefix.with_suffix('.rom.hex')).read_text().splitlines()]
            binary = [int(x, 2) for x in (prefix.with_suffix('.rom.bin')).read_text().splitlines()]
            self.assertEqual(hexadecimal, binary)
            self.assertEqual(len(hexadecimal), 1024)

    def test_pong_long_run_bounds(self):
        p = model('pong', tick_div=500)
        for i in range(120000):
            if i % 2000 == 0:
                p.inject(1 << ((i // 2000) % 4))
            p.step()
            if i % 400 == 0:
                self.assertTrue(1 <= p.ram[0] <= 6)
                self.assertTrue(1 <= p.ram[1] <= 6)
                self.assertTrue(0 <= p.ram[2] <= 7)
                self.assertTrue(0 <= p.ram[3] <= 7)
        self.assertGreater(sum(p.score), 0)

    def test_pong_collision_and_anti_collision(self):
        p = model('pong', tick_div=500)
        # Force the next physics step to check left paddle at y=3.
        p.run(80)  # Execute startup RAM initialization first.
        p.ram[0] = 3
        p.ram[2] = 1
        p.ram[3] = 2
        p.ram[4] = 0xFFFF
        p.ram[5] = 1
        p.run(650, stop=lambda x: x.ram[2] == 1 and x.ram[4] == 1)
        self.assertEqual(p.ram[4], 1, 'Paddle must reverse horizontal direction')
        self.assertEqual(p.score[1], 0, 'Paddle should reflect close ball')
        # A miss and score are also covered by normal game progression.


if __name__ == '__main__':
    unittest.main()
