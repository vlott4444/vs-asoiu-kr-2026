"""Cocotb/Pygame bridge: real keyboard events -> Verilog MMIO -> live graphics.

This test never drives game logic directly. Only key_valid/key_data and reset
are driven; all motion, collision checks and pixels are computed by Verilog CPU.
"""
import os
from pathlib import Path
import cocotb
from cocotb.triggers import Timer, FallingEdge, RisingEdge
from pong_render import ball_visible
from keyboard_input import is_reset_keydown


@cocotb.test()
async def live_application(dut):
    try:
        import pygame
    except ImportError as error:
        raise RuntimeError('Install pygame: python -m pip install pygame') from error

    mode = os.environ.get('SOC_MODE', 'pong')
    pygame.init()
    clock = pygame.time.Clock()
    font = pygame.font.SysFont('monospace', 24)
    big = pygame.font.SysFont('monospace', 32, bold=True)
    hint_font = pygame.font.SysFont('monospace', 16)
    # Display-only sizing constants; the SoC LED matrix remains 8 x 8.
    window_width = 560
    cell_step = 50
    cell_size = 44
    field_left = (window_width - (7 * cell_step + cell_size)) // 2
    if mode == 'pong':
        pygame.display.set_caption('Variant 15 | Pong | Verilog + cocotb')
        # Read the six original text lines exactly as supplied by the user.
        # splitlines() removes newline delimiters, not significant spaces.
        logo_path = Path(__file__).resolve().parent.parent / 'assets' / 'ascii-art.txt'
        logo_lines = logo_path.read_text(encoding='utf-8').splitlines()
        if not logo_lines:
            raise RuntimeError('Empty ASCII logo: assets/ascii-art.txt')
        monospace_path = next((path for path in (
            pygame.font.match_font('menlo'),
            pygame.font.match_font('dejavusansmono'),
            pygame.font.match_font('liberationmono'),
            pygame.font.match_font('couriernew'),
            pygame.font.match_font('courier'),
        ) if path), None)
        if monospace_path is None:
            raise RuntimeError('No monospaced font found for ASCII logo')
        # Use a smaller logo and scoreboard so they fit on a laptop.
        score_font = pygame.font.SysFont('monospace', 26, bold=True)
        controls_font = pygame.font.SysFont('monospace', 19)
        hint_font = pygame.font.SysFont('monospace', 14)
        score_width = score_font.size('000 : 000')[0]
        title_width = window_width - 16 - 18 - score_width - 18
        for font_size in range(18, 11, -1):
            logo_font = pygame.font.Font(monospace_path, font_size)
            if max(logo_font.size(line)[0] for line in logo_lines) <= title_width:
                break
        logo_y = 10
        logo_line_height = logo_font.get_linesize()
        hint_y = logo_y + len(logo_lines) * logo_line_height + 10
        field_top = hint_y + hint_font.get_linesize() + 16
        controls_y = field_top + 8 * cell_step + 16
        reset_y = controls_y + 32
        screen = pygame.display.set_mode((window_width, reset_y + 40))
    else:
        screen = pygame.display.set_mode((580, 600))
        pygame.display.set_caption('Variant 15 | Elevator | Verilog + cocotb')
        field_top = 92
    dut.rst.value = 1
    dut.key_valid.value = 0
    dut.key_data.value = 0
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await FallingEdge(dut.clk)
    # Physical scancodes still identify W/S with a non-Latin keyboard layout.
    key_bits = {pygame.K_w: 1, pygame.K_s: 2,
                pygame.K_UP: 4, pygame.K_DOWN: 8}
    scancode_bits = {getattr(pygame, 'KSCAN_W', 26): 1,
                     getattr(pygame, 'KSCAN_S', 22): 2,
                     getattr(pygame, 'KSCAN_UP', 82): 4,
                     getattr(pygame, 'KSCAN_DOWN', 81): 8}
    held_keys = 0
    next_repeat = {1: 0, 2: 0, 4: 0, 8: 0}
    last_score = (0, 0)
    goal_text = ''
    goal_text_until = 0
    reset_text_until = 0
    running = True
    while running:
        new_event = 0
        reset_requested = False
        now = pygame.time.get_ticks()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == getattr(pygame, 'WINDOWFOCUSLOST', -1):
                held_keys = 0
            if event.type in (pygame.KEYDOWN, pygame.KEYUP):
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    running = False
                if is_reset_keydown(event, pygame):
                    reset_requested = True
                if mode == 'pong':
                    bit = key_bits.get(event.key, 0)
                    if not bit:
                        bit = scancode_bits.get(getattr(event, 'scancode', -1), 0)
                    if event.type == pygame.KEYDOWN and bit:
                        if not held_keys & bit:
                            new_event |= bit
                            next_repeat[bit] = now + 190
                        held_keys |= bit
                    elif event.type == pygame.KEYUP:
                        held_keys &= ~bit
                if mode == 'elevator' and event.type == pygame.KEYDOWN:
                    internal = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4]
                    external = [pygame.K_q, pygame.K_w, pygame.K_e, pygame.K_t]
                    if event.key in internal:
                        new_event |= (1 << (4 + internal.index(event.key)))
                    if event.key in external:
                        new_event |= (1 << (8 + external.index(event.key)))
        if not running:
            break
        if reset_requested:
            # Clear pending GUI input and hold synchronous reset for several
            # rising edges. The Pong firmware reinitializes RAM after boot.
            held_keys = 0
            new_event = 0
            next_repeat = {1: 0, 2: 0, 4: 0, 8: 0}
            dut.key_valid.value = 0
            dut.key_data.value = 0
            await FallingEdge(dut.clk)
            dut.rst.value = 1
            for _ in range(4):
                await FallingEdge(dut.clk)
            dut.rst.value = 0
            last_score = (0, 0)
            goal_text = ''
            goal_text_until = 0
            reset_text_until = now + 800
            dut._log.info('Keyboard reset requested: CPU and MMIO reset asserted')
        if mode == 'pong':
            # Repeat with a controlled rate instead of one input per video frame.
            for bit in (1, 2, 4, 8):
                if held_keys & bit and now >= next_repeat[bit]:
                    new_event |= bit
                    next_repeat[bit] = now + 170
        # One simulated rising clock edge is sufficient. MMIO latches events.
        if new_event:
            await FallingEdge(dut.clk)
            dut.key_data.value = new_event
            dut.key_valid.value = 1
            await RisingEdge(dut.clk)
            await FallingEdge(dut.clk)
            dut.key_data.value = 0
            dut.key_valid.value = 0
        # Free-running RTL clock, ~2200 cycles of real CPU per visual frame.
        await Timer(22000, unit='ns')
        if int(dut.halted.value):
            raise RuntimeError(
                'Simulated CPU halted. Check that the ROM/RAM firmware files were loaded '
                'and that the simulator starts from the project root.'
            )
        screen.fill((9, 9, 9))
        if mode == 'pong':
            s1 = int(dut.score_p1.value)
            s2 = int(dut.score_p2.value)
            if (s1, s2) != last_score:
                left_scored = ((s1 - last_score[0]) & 255) != 0
                goal_text = 'POINT FOR LEFT PLAYER!' if left_scored else 'POINT FOR RIGHT PLAYER!'
                goal_text_until = now + 900
                last_score = (s1, s2)
            # Render the supplied ASCII text with fixed-width glyphs and
            # fixed line spacing, preserving every slash, underscore and space.
            for i, line in enumerate(logo_lines):
                screen.blit(logo_font.render(line, True, (245, 245, 245)),
                            (18, logo_y + i * logo_line_height))
            score_surface = score_font.render(f'{s1:03d} : {s2:03d}', True, (245, 245, 245))
            screen.blit(score_surface, (window_width - 18 - score_surface.get_width(), 18))
            if now < reset_text_until:
                hint = 'GAME RESET'
            elif now < goal_text_until:
                hint = goal_text
            else:
                hint = 'EDGE HIT: DIAGONAL   CENTER: STRAIGHT'
            hint_color = (255, 255, 255) if now < max(reset_text_until, goal_text_until) else (168, 168, 168)
            hint_surface = hint_font.render(hint, True, hint_color)
            screen.blit(hint_surface, ((window_width - hint_surface.get_width()) // 2, hint_y))
            raw = int(dut.led_matrix.value)
            bx = int(dut.ball_x.value)
            by = int(dut.ball_y.value)
            draw_ball = ball_visible(raw, bx, by)
            for y in range(8):
                row = (raw >> (8 * y)) & 0xFF
                for x in range(8):
                    active = (row >> x) & 1
                    rect = pygame.Rect(field_left + x * cell_step, field_top + y * cell_step, cell_size, cell_size)
                    color = (32, 32, 32)
                    # A missed ball may reach x=0/7, but that pixel is not a
                    # paddle segment. Do not color it as part of a paddle.
                    is_ball_cell = active and (x == bx and y == by)
                    if active and not is_ball_cell and x == 0:
                        color = (235, 235, 235)
                    elif active and not is_ball_cell and x == 7:
                        color = (175, 175, 175)
                    pygame.draw.rect(screen, color, rect, border_radius=6)
            # Ball coordinates come from the same atomic MMIO frame as the LED rows.
            # The ball uses a separate circle marker; hits stop at x=1/6.
            # At x=0/7 after a miss, the ball is NOT painted as a paddle.
            if 0 <= bx < 8 and 0 <= by < 8 and (raw & (1 << (8 * by + bx))):
                cx = field_left + bx * cell_step + cell_size // 2
                cy = field_top + by * cell_step + cell_size // 2
                pygame.draw.circle(screen, (255, 255, 255), (cx, cy), 15)
                pygame.draw.circle(screen, (80, 80, 80), (cx, cy), 15, 2)
            controls = controls_font.render('P1: W/S       P2: UP/DOWN', True, (225, 225, 225))
            reset = controls_font.render('R: reset        ESC: exit', True, (155, 155, 155))
            screen.blit(controls, ((window_width - controls.get_width()) // 2, controls_y))
            screen.blit(reset, ((window_width - reset.get_width()) // 2, reset_y))
        else:
            state = int(dut.lift_state.value)
            floor, moving, door_open = state & 3, bool(state & 4), bool(state & 8)
            screen.blit(big.render('ELEVATOR 4 FLOORS', True, (245, 245, 245)), (90, 24))
            for i in range(3, -1, -1):
                y = 110 + (3 - i) * 90
                selected = (i == floor)
                color = (200, 200, 200) if selected else (45, 45, 45)
                pygame.draw.rect(screen, color, pygame.Rect(125, y, 315, 74), border_radius=10)
                label = f'FLOOR {i + 1}'
                if selected:
                    label += '  DOOR OPEN' if door_open else ('  MOVING' if moving else '  IDLE')
                screen.blit(font.render(label, True, (245, 245, 245)), (140, y + 22))
            screen.blit(font.render('Cabin: 1 2 3 4   Hall: Q W E T', True, (220, 220, 220)), (45, 490))
            screen.blit(font.render('R: reset   ESC: exit', True, (155, 155, 155)), (120, 544))
        pygame.display.flip()
        clock.tick(30)
    pygame.quit()
