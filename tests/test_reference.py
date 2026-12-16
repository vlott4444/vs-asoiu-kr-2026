import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from assembler import assemble, encode  # noqa: E402
from reference_model import SoCModel  # noqa: E402
from pong_render import ball_visible  # noqa: E402


def model(name, tick_div=128):
    return SoCModel(ROOT / 'build' / f'{name}.rom.hex',
                    ROOT / 'build' / f'{name}.ram.hex', tick_div=tick_div)


class IntegrationTests(unittest.TestCase):
    def test_renderer_keeps_ball_outside_paddles(self):
        # Paddle left at rows 2,3,4. A missed ball at row 6 is an extra LED.
        left = sum(1 << (8 * y) for y in (2, 3, 4))
        self.assertTrue(ball_visible(left | (1 << (8 * 6)), 0, 6))
        self.assertFalse(ball_visible(left, 0, 3))
        # The same rendering rule applies to the right paddle at x=7.
        right = sum(1 << (8 * y + 7) for y in (2, 3, 4))
        self.assertTrue(ball_visible(right | (1 << (8 * 6 + 7)), 7, 6))
        self.assertFalse(ball_visible(right, 7, 4))
        self.assertTrue(ball_visible(1 << (8 * 3 + 4), 4, 3))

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
        p = model('pong', tick_div=100000000)
        p.run(400)
        old_p1 = p.ram[0]
        old_p2 = p.ram[1]
        p.inject(1 | 8)  # P1 up, P2 down, ball still near centre
        p.run(400)
        self.assertTrue(any(p.matrix), 'Input must produce a LED frame')
        self.assertEqual(p.ram[0], old_p1 - 1)
        self.assertEqual(p.ram[1], old_p2 + 1)
        self.assertEqual(p.pending, 0)
        # Scoring is a separate autonomous scenario with a fast model timer.
        p = model('pong', tick_div=500)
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

    def test_pong_atomic_frame_and_input_redraw(self):
        p = model('pong', tick_div=40000)
        p.run(120)
        self.assertEqual(p.matrix, [0] * 8)
        p.inject(1 | 8)
        p.run(400)
        self.assertEqual(p.ram[0], 2, 'P1 up was ignored')
        self.assertEqual(p.ram[1], 4, 'P2 down was ignored')
        self.assertTrue(any(p.matrix), 'Input must redraw even without a ball tick')
        before = p.matrix[:]
        p.write(0xF011, 0x55)
        self.assertEqual(p.matrix, before, 'Staging write affected live LED matrix')
        self.assertEqual(p.read(0xF011), 0x55)
        p.write(0xF019, 7)
        p.write(0xF01A, 2)
        self.assertNotEqual(p.ball, [7, 2], 'Uncommitted ball position leaked')
        p.write(0xF018, 1)
        self.assertEqual(p.matrix[1], 0x55, 'Atomic frame commit failed')
        self.assertEqual(p.ball, [7, 2], 'Ball position was not committed atomically')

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


    def test_pong_angle_depends_on_paddle_contact(self):
        """The ball stops beside the paddle and COLLISION_CHK selects a bounce."""
        game_pc = assemble(ROOT / 'asm' / 'pong.asm')[2]['game']
        for left in (True, False):
            for impact in (-1, 0, 1):
                with self.subTest(left=left, impact=impact):
                    p = model('pong', tick_div=100000000)
                    p.run(400, stop=lambda x: x.pc == game_pc)
                    p.ram[0] = p.ram[1] = 3
                    p.ram[2] = 1 if left else 6
                    p.ram[3] = 3 + impact
                    p.ram[4] = 0xFFFF if left else 1
                    p.ram[5] = 0
                    p.tick += 1
                    steps = p.steps
                    p.run(600, stop=lambda x: x.pc == game_pc and x.steps > steps)
                    self.assertEqual(p.ram[4], 1 if left else 0xFFFF)
                    self.assertEqual(p.ram[2], 1 if left else 6)
                    self.assertEqual(p.ball, [p.ram[2], p.ram[3]])
                    self.assertTrue(p.matrix[p.ram[3]] & (1 << p.ram[2]))
                    self.assertEqual(p.ram[5], impact & 0xFFFF)
                    self.assertEqual(p.ram[10:12], [0, 0])
                    self.assertEqual(sum(p.score), 0)

    def test_pong_edge_is_diagonal_on_every_step_not_zigzag(self):
        """Both sides: an edge shot moves exactly one X and one Y every tick."""
        game_pc = assemble(ROOT / 'asm' / 'pong.asm')[2]['game']
        for left in (True, False):
            for impact in (-1, 1):
                with self.subTest(left=left, impact=impact):
                    p = model('pong', tick_div=100000000)
                    p.run(400, stop=lambda x: x.pc == game_pc)
                    p.ram[0] = p.ram[1] = 3
                    p.ram[2] = 1 if left else 6
                    p.ram[3] = 3 + impact
                    p.ram[4] = 0xFFFF if left else 1
                    p.ram[5] = 0
                    p.tick += 1
                    steps = p.steps
                    p.run(600, stop=lambda x: x.pc == game_pc and x.steps > steps)
                    self.assertEqual(p.ram[5], impact & 0xFFFF)
                    self.assertEqual(p.ram[12], 1)
                    self.assertEqual(p.ram[10:12], [0, 0])
                    for _ in range(2):
                        old_x, old_y = p.ram[2:4]
                        p.tick += 1
                        steps = p.steps
                        p.run(600, stop=lambda x: x.pc == game_pc and x.steps > steps)
                        self.assertEqual(abs(p.ram[2] - old_x), 1)
                        self.assertEqual(abs(p.ram[3] - old_y), 1)
                        self.assertEqual(p.ram[10:12], [0, 0])

    def test_pong_five_serve_variations(self):
        game_pc = assemble(ROOT / 'asm' / 'pong.asm')[2]['game']
        p = model('pong', tick_div=100000000)
        p.run(400, stop=lambda x: x.pc == game_pc)
        cases = ((1, 4, 0xFFFF), (2, 2, 1), (3, 5, 0xFFFF),
                 (4, 1, 1), (0, 3, 0))
        for pattern, y, vertical in cases:
            with self.subTest(pattern=pattern):
                p.ram[2] = 7
                p.ram[3] = 6
                p.ram[4] = 1
                p.ram[5] = 0
                p.ram[13] = 0
                p.tick += 1
                steps = p.steps
                p.run(600, stop=lambda x: x.pc == game_pc and x.steps > steps)
                self.assertEqual(p.ram[9], pattern)
                self.assertEqual(p.ram[5], vertical)
                self.assertEqual(p.ram[2:4], [4, y])
                self.assertEqual(p.ram[10:12], [0, 0])
        self.assertEqual(p.score[0], 5)

    def test_pong_collision_and_anti_collision(self):
        p = model('pong', tick_div=500)
        # Force the next physics step to check left paddle at y=3.
        p.run(80)  # Execute startup RAM initialization first.
        p.ram[0] = 3
        p.ram[2] = 2
        p.ram[3] = 2
        p.ram[4] = 0xFFFF
        p.ram[5] = 1
        p.run(650, stop=lambda x: x.ram[2] == 1 and x.ram[4] == 1)
        self.assertEqual(p.ram[4], 1, 'Paddle must reverse horizontal direction')
        self.assertEqual(p.score[1], 0, 'Paddle should reflect close ball')
        self.assertEqual(p.ram[2], 1, 'Ball must bounce next to paddle, not on it')
        # A miss and score are covered by tests for both edges.


    def test_pong_ball_reaches_top_and_bottom_rows(self):
        game_pc = assemble(ROOT / 'asm' / 'pong.asm')[2]['game']
        for start_y, vertical, expected_y, expected_dy in (
                (1, 0xFFFF, 0, 1), (6, 1, 7, 0xFFFF)):
            with self.subTest(start_y=start_y):
                p = model('pong', tick_div=100000000)
                p.run(500, stop=lambda x: x.pc == game_pc)
                p.ram[2] = 4
                p.ram[3] = start_y
                p.ram[4] = 1
                p.ram[5] = vertical
                p.ram[10] = 0
                p.tick += 1
                steps = p.steps
                p.run(700, stop=lambda x: x.pc == game_pc and x.steps > steps)
                self.assertEqual(p.ram[3], expected_y)
                self.assertEqual(p.ram[5], expected_dy)
                self.assertEqual(p.ball, [5, expected_y])
                self.assertTrue(p.matrix[expected_y] & (1 << 5))

    def test_pong_missed_ball_visible_before_goal_and_goal_pause(self):
        game_pc = assemble(ROOT / 'asm' / 'pong.asm')[2]['game']
        p = model('pong', tick_div=100000000)
        p.run(500, stop=lambda x: x.pc == game_pc)
        p.ram[0] = 1  # left paddle spans rows 0,1,2
        p.ram[2] = 1
        p.ram[3] = 6
        p.ram[4] = 0xFFFF
        p.ram[5] = 0
        p.tick += 1
        steps = p.steps
        p.run(700, stop=lambda x: x.pc == game_pc and x.steps > steps)
        self.assertEqual(p.ram[2], 0)
        self.assertEqual(p.ball, [0, 6])
        self.assertEqual(sum(p.score), 0)
        self.assertTrue(p.matrix[6] & 1, 'Missed ball must appear in outermost column')

        p.tick += 1
        steps = p.steps
        p.run(700, stop=lambda x: x.pc == game_pc and x.steps > steps)
        self.assertEqual(p.score, [0, 1])
        self.assertEqual(p.ram[2:4], [4, 4])
        self.assertEqual(p.ram[13], 3)
        for _ in range(3):
            p.tick += 1
            steps = p.steps
            p.run(700, stop=lambda x: x.pc == game_pc and x.steps > steps)
            self.assertEqual(p.ram[2:4], [4, 4], 'Serve should pause after a point')
        self.assertEqual(p.ram[13], 0)

    def test_pong_right_side_miss_visible_before_goal(self):
        game_pc = assemble(ROOT / 'asm' / 'pong.asm')[2]['game']
        p = model('pong', tick_div=100000000)
        p.run(500, stop=lambda x: x.pc == game_pc)
        p.ram[1] = 1
        p.ram[2] = 6
        p.ram[3] = 6
        p.ram[4] = 1
        p.ram[5] = 0
        p.tick += 1
        steps = p.steps
        p.run(700, stop=lambda x: x.pc == game_pc and x.steps > steps)
        self.assertEqual(p.ram[2], 7)
        self.assertEqual(p.ball, [7, 6])
        self.assertEqual(sum(p.score), 0)
        self.assertTrue(p.matrix[6] & 128)
        p.tick += 1
        steps = p.steps
        p.run(700, stop=lambda x: x.pc == game_pc and x.steps > steps)
        self.assertEqual(p.score, [1, 0])


    def test_pong_paddle_faces_not_outer_walls(self):
        """A ball touching a paddle is held at x=1/6 on the impact frame."""
        game_pc = assemble(ROOT / 'asm' / 'pong.asm')[2]['game']
        for left in (True, False):
            with self.subTest(left=left):
                p = model('pong', tick_div=100000000)
                p.run(600, stop=lambda x: x.pc == game_pc)
                p.ram[0] = p.ram[1] = 3
                p.ram[2] = 1 if left else 6
                p.ram[3] = 3
                p.ram[4] = 0xFFFF if left else 1
                p.ram[5] = 0
                p.tick += 1
                start = p.steps
                p.run(750, stop=lambda x: x.pc == game_pc and x.steps > start)
                self.assertEqual(p.ball, [1 if left else 6, 3])
                self.assertEqual(p.ram[4], 1 if left else 0xFFFF)
                self.assertEqual(sum(p.score), 0)
                p.tick += 1
                start = p.steps
                p.run(750, stop=lambda x: x.pc == game_pc and x.steps > start)
                self.assertEqual(p.ball, [2 if left else 5, 3])

    def test_pong_misses_reach_boundary_without_false_paddle_and_late_hit(self):
        """An outermost pixel is a missed ball, not an extra paddle segment."""
        game_pc = assemble(ROOT / 'asm' / 'pong.asm')[2]['game']
        for left in (True, False):
            with self.subTest(left=left):
                p = model('pong', tick_div=100000000)
                p.run(600, stop=lambda x: x.pc == game_pc)
                p.ram[0] = p.ram[1] = 4  # paddle spans 3..5, missing y=6
                p.ram[2] = 2 if left else 5
                p.ram[3] = 6
                p.ram[4] = 0xFFFF if left else 1
                p.ram[5] = 0
                for expected_x in ((1, 0) if left else (6, 7)):
                    p.tick += 1
                    start = p.steps
                    p.run(750, stop=lambda x: x.pc == game_pc and x.steps > start)
                    self.assertEqual(p.ball, [expected_x, 6])
                    self.assertEqual(sum(p.score), 0)
                    self.assertEqual(p.ram[4], 0xFFFF if left else 1)
                    if expected_x in (0, 7):
                        self.assertFalse(p.ram[0 if left else 1] - 1 <= 6 <=
                                         p.ram[0 if left else 1] + 1)
                # A key press cannot move the paddle into an already-missed ball.
                p.inject(2 if left else 8)
                before = p.ram[0 if left else 1]
                start = p.steps
                p.run(500, stop=lambda x: x.pc == game_pc and x.steps > start)
                self.assertEqual(p.ram[0 if left else 1], before)
                self.assertEqual(p.pending, 0)
                p.tick += 1
                start = p.steps
                p.run(750, stop=lambda x: x.pc == game_pc and x.steps > start)
                self.assertEqual(p.score, [0, 1] if left else [1, 0])

    def test_pong_corner_bounce_never_wraps_offscreen(self):
        """An outward paddle reflection on top/bottom row stays within 8x8."""
        game_pc = assemble(ROOT / 'asm' / 'pong.asm')[2]['game']
        for y, dy, next_y, next_dy in ((0, 0xFFFF, 1, 1), (7, 1, 6, 0xFFFF)):
            with self.subTest(y=y):
                p = model('pong', tick_div=100000000)
                p.run(600, stop=lambda x: x.pc == game_pc)
                p.ram[2] = 4
                p.ram[3] = y
                p.ram[4] = 0xFFFF
                p.ram[5] = dy
                p.ram[10] = 0
                p.tick += 1
                start = p.steps
                p.run(750, stop=lambda x: x.pc == game_pc and x.steps > start)
                self.assertEqual(p.ball, [3, next_y])
                self.assertEqual(p.ram[5], next_dy)
                self.assertTrue(p.matrix[next_y] & (1 << 3))

    def test_pong_long_randomized_input_no_ball_paddle_overlap(self):
        """Check only published frames, not intermediate staging writes."""
        game_pc = assemble(ROOT / 'asm' / 'pong.asm')[2]['game']
        p = model('pong', tick_div=450)
        checked = 0
        for i in range(100000):
            if i % 900 == 0:
                p.inject((1, 2, 4, 8)[(i // 900) % 4])
            p.step()
            if p.pc != game_pc or p.ball != p.ram[2:4]:
                continue
            bx, by = p.ball
            self.assertTrue(0 <= bx <= 7 and 0 <= by <= 7)
            if bx in (0, 7):
                paddle_y = p.ram[0 if bx == 0 else 1]
                self.assertFalse(paddle_y - 1 <= by <= paddle_y + 1,
                                 'Ball overlaps a paddle instead of a miss lane')
            checked += 1
        self.assertGreater(checked, 50)
        self.assertGreater(sum(p.score), 0)


if __name__ == '__main__':
    unittest.main()
