#!/usr/bin/env python3
"""Independent executable ISA model for quick functional checks.

This is not an RTL simulator, and passing these checks does not replace
Icarus/Verilator simulation of rtl/*.v.
"""
from pathlib import Path


class SoCModel:
    def __init__(self, rom_file, ram_file, tick_div=128):
        self.rom = [int(x, 16) for x in Path(rom_file).read_text().splitlines()]
        self.ram = [int(x, 16) for x in Path(ram_file).read_text().splitlines()]
        self.reg = [0] * 8
        self.pc = 0
        self.cycles = 0
        self.steps = 0
        self.pending = 0
        self.tick = 0
        self.tick_div = tick_div
        self.matrix = [0] * 8
        self.staging_matrix = [0] * 8
        self.ball = [4, 3]
        self.staging_ball = [4, 3]
        self.lift = 0
        self.score = [0, 0]
        self.halted = False
        self.event_history = []

    def inject(self, bits):
        self.pending |= bits & 0xFFFF

    def clock(self, cycles=1):
        old = self.cycles
        self.cycles += cycles
        self.tick = (self.tick + self.cycles // self.tick_div - old // self.tick_div) & 0xFFFF

    def read(self, address):
        if 0 <= address < 256:
            return self.ram[address]
        if address == 0xF000: return self.pending
        if address == 0xF001: return int(self.pending != 0)
        if address == 0xF020: return self.lift
        if address == 0xF022: return ((self.pending >> 4) | (self.pending >> 8)) & 15
        if address in (0xF019, 0xF01A): return self.staging_ball[address - 0xF019]
        if address == 0xF030: return self.tick
        if address == 0xF031: return self.score[0]
        if address == 0xF032: return self.score[1]
        if 0xF010 <= address <= 0xF017: return self.staging_matrix[address - 0xF010]
        return 0

    def write(self, address, data):
        data &= 0xFFFF
        if 0 <= address < 256:
            self.ram[address] = data
        elif address == 0xF002:
            self.pending &= ~data
        elif 0xF010 <= address <= 0xF017:
            self.staging_matrix[address - 0xF010] = data & 255
        elif address == 0xF018:
            self.matrix[:] = self.staging_matrix
            self.ball[:] = self.staging_ball
        elif address in (0xF019, 0xF01A):
            self.staging_ball[address - 0xF019] = data & 7
        elif address == 0xF020:
            self.lift = data
            self.event_history.append((self.steps, 'lift', data))
        elif address in (0xF031, 0xF032):
            self.score[address - 0xF031] = data & 255
            self.event_history.append((self.steps, 'score', tuple(self.score)))

    def step(self):
        if self.halted:
            self.clock(2)
            return
        self.clock(1)  # FETCH
        instr = self.rom[self.pc] if 0 <= self.pc < len(self.rom) else 0xD000
        op = instr >> 12
        rd = (instr >> 9) & 7
        rs = (instr >> 6) & 7
        rt = (instr >> 3) & 7
        imm = instr & 63
        if imm & 32: imm -= 64
        a = self.reg[rd] if op in (10, 11) else self.reg[rs]
        b = self.reg[rs] if op in (10, 11) else (self.reg[rd] if op == 9 else self.reg[rt])
        nxt = (self.pc + 1) & 0xFFFF
        value = None
        if op == 0: value = a + b
        elif op == 1: value = a - b
        elif op == 2: value = a & b
        elif op == 3: value = a | b
        elif op == 4: value = a ^ b
        elif op == 5: value = ~a
        elif op == 6: value = int((a if a < 0x8000 else a - 0x10000) <
                                 (b if b < 0x8000 else b - 0x10000))
        elif op == 7: value = a + imm
        elif op == 8: value = self.read((a + imm) & 0xFFFF)
        elif op == 9: self.write((a + imm) & 0xFFFF, b)
        elif op == 10:
            if a == b: nxt = (nxt + imm) & 0xFFFF
        elif op == 11:
            if a != b: nxt = (nxt + imm) & 0xFFFF
        elif op == 12: nxt = instr & 0x0FFF
        elif op == 13: self.halted = True
        elif op == 14: value = int(a <= b + 1 and a + 1 >= b)
        elif op == 15: value = (instr & 0x1FF) << 7
        else: raise AssertionError(f'Unsupported opcode: {op}')
        if value is not None and rd:
            self.reg[rd] = value & 0xFFFF
        self.pc = nxt if not self.halted else self.pc
        self.reg[0] = 0
        self.clock(1)  # EXEC
        self.steps += 1

    def run(self, n, stop=None):
        for _ in range(n):
            self.step()
            if self.halted or (stop and stop(self)):
                return


if __name__ == '__main__':
    p = SoCModel('build/sort.rom.hex', 'build/sort.ram.hex')
    p.run(4000)
    print('Sort:', p.ram[:10], 'halted:', p.halted, 'instructions:', p.steps)
