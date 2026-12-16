"""Cocotb/Pygame bridge: real keyboard events -> Verilog MMIO -> live graphics.

This test never drives game logic directly. Only key_valid/key_data and reset
are driven; all motion, collision checks and pixels are computed by Verilog CPU.
"""
import os
import cocotb
from cocotb.triggers import Timer, FallingEdge, RisingEdge


@cocotb.test()
async def live_application(dut):
    try:
        import pygame
    except ImportError as error:
        raise RuntimeError('Install pygame: python -m pip install pygame') from error

    mode = os.environ.get('SOC_MODE', 'pong')
    pygame.init()
    if mode == 'pong':
        screen = pygame.display.set_mode((660, 720))
        pygame.display.set_caption('Variant 15 | Pong | Verilog + cocotb')
    else:
        screen = pygame.display.set_mode((580, 600))
        pygame.display.set_caption('Variant 15 | Elevator | Verilog + cocotb')
    clock = pygame.time.Clock()
    font = pygame.font.SysFont('monospace', 24)
    big = pygame.font.SysFont('monospace', 32, bold=True)
    dut.rst.value = 1
    dut.key_valid.value = 0
    dut.key_data.value = 0
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await FallingEdge(dut.clk)
    running = True
    while running:
        new_event = 0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                if event.key == pygame.K_r:
                    dut.rst.value = 1
                    await FallingEdge(dut.clk)
                    await FallingEdge(dut.clk)
                    dut.rst.value = 0
                if mode == 'elevator':
                    internal = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4]
                    external = [pygame.K_q, pygame.K_w, pygame.K_e, pygame.K_t]
                    if event.key in internal:
                        new_event |= (1 << (4 + internal.index(event.key)))
                    if event.key in external:
                        new_event |= (1 << (8 + external.index(event.key)))
        if not running:
            break
        if mode == 'pong':
            held = pygame.key.get_pressed()
            if held[pygame.K_w]: new_event |= 1
            if held[pygame.K_s]: new_event |= 2
            if held[pygame.K_UP]: new_event |= 4
            if held[pygame.K_DOWN]: new_event |= 8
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
        screen.fill((14, 21, 33))
        if mode == 'pong':
            s1 = int(dut.score_p1.value)
            s2 = int(dut.score_p2.value)
            screen.blit(big.render(f'PONG   {s1:03d} : {s2:03d}', True, (240, 240, 235)), (80, 20))
            raw = int(dut.led_matrix.value)
            for y in range(8):
                row = (raw >> (8 * y)) & 0xFF
                for x in range(8):
                    active = (row >> x) & 1
                    rect = pygame.Rect(73 + x * 64, 92 + y * 64, 56, 56)
                    color = (72, 218, 180) if active else (30, 43, 61)
                    pygame.draw.rect(screen, color, rect, border_radius=8)
            screen.blit(font.render('P1: W/S       P2: UP/DOWN', True, (205, 215, 225)), (130, 630))
            screen.blit(font.render('R: reset        ESC: exit', True, (148, 166, 183)), (135, 668))
        else:
            state = int(dut.lift_state.value)
            floor, moving, door_open = state & 3, bool(state & 4), bool(state & 8)
            screen.blit(big.render('ELEVATOR 4 FLOORS', True, (240, 240, 235)), (90, 24))
            for i in range(3, -1, -1):
                y = 110 + (3 - i) * 90
                selected = (i == floor)
                color = (64, 201, 164) if selected else (38, 55, 75)
                pygame.draw.rect(screen, color, pygame.Rect(125, y, 315, 74), border_radius=10)
                label = f'FLOOR {i + 1}'
                if selected:
                    label += '  DOOR OPEN' if door_open else ('  MOVING' if moving else '  IDLE')
                screen.blit(font.render(label, True, (240, 240, 240)), (140, y + 22))
            screen.blit(font.render('Cabin: 1 2 3 4   Hall: Q W E T', True, (215, 225, 233)), (45, 490))
            screen.blit(font.render('R: reset   ESC: exit', True, (148, 166, 183)), (120, 544))
        pygame.display.flip()
        clock.tick(30)
    pygame.quit()
