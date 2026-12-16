#!/usr/bin/env python3
"""Two-pass assembler for the Variant-15 16-bit RISC ISA.

Usage: python tools/assembler.py asm/sort.asm --name sort
       python tools/assembler.py asm/pong.asm --name pong
Outputs padded ROM/RAM images for $readmemh and binary ROM for $readmemb.
"""
import argparse
import ast
import json
import re
from pathlib import Path

OP = {
    'ADD': 0x0, 'SUB': 0x1, 'AND': 0x2, 'OR': 0x3,
    'XOR': 0x4, 'NOT': 0x5, 'SLT': 0x6, 'ADDI': 0x7,
    'LW': 0x8, 'SW': 0x9, 'BEQ': 0xA, 'BNE': 0xB,
    'JMP': 0xC, 'HALT': 0xD, 'COLLISION_CHK': 0xE, 'LUI': 0xF,
}
ROM_SIZE = 1024
RAM_SIZE = 256


def calc(expr, labels):
    """Evaluate integer arithmetic without Python eval (labels and simple operators)."""
    node = ast.parse(expr.strip(), mode='eval').body

    def walk(v):
        if isinstance(v, ast.Constant) and type(v.value) is int:
            return v.value
        if isinstance(v, ast.Name) and v.id in labels:
            return labels[v.id]
        if isinstance(v, ast.UnaryOp):
            x = walk(v.operand)
            if isinstance(v.op, ast.USub):
                return -x
            if isinstance(v.op, ast.UAdd):
                return x
            if isinstance(v.op, ast.Invert):
                return ~x
        if isinstance(v, ast.BinOp):
            x, y = walk(v.left), walk(v.right)
            if isinstance(v.op, ast.Add): return x + y
            if isinstance(v.op, ast.Sub): return x - y
            if isinstance(v.op, ast.Mult): return x * y
            if isinstance(v.op, ast.BitOr): return x | y
            if isinstance(v.op, ast.BitAnd): return x & y
            if isinstance(v.op, ast.LShift): return x << y
            if isinstance(v.op, ast.RShift): return x >> y
        raise ValueError(f'Unsupported constant expression: {expr}')

    return walk(node)


def register(s):
    match = re.fullmatch(r'R([0-7])', s.strip().upper())
    if not match:
        raise ValueError(f'Expected R0..R7, received {s}')
    return int(match.group(1))


def fields(line):
    line = re.split(r';|#|//', line, maxsplit=1)[0].strip()
    return line


def parse_instruction(line):
    name, *rest = line.strip().split(None, 1)
    args = [v.strip() for v in rest[0].split(',')] if rest else []
    return name.upper(), args


def expand_li(args, labels):
    if len(args) != 2:
        raise ValueError('LI expects LI Rd, imm')
    rd = args[0]
    value = calc(args[1], labels)
    if not -32768 <= value <= 65535:
        raise ValueError(f'LI immediate out of range: {value}')
    if -32 <= value <= 31:
        return [('ADDI', [rd, 'R0', str(value)])]
    unsigned = value & 0xFFFF
    high, low = unsigned >> 7, unsigned & 127
    out = [('LUI', [rd, str(high)])]
    while low:
        step = min(31, low)
        out.append(('ADDI', [rd, rd, str(step)]))
        low -= step
    return out


def is_symbolic(expr):
    return bool(re.search(r'[A-Za-z_]', expr))


def size_of(op, args, labels):
    if op == 'LI': return len(expand_li(args, labels))
    if op in ('BEQ', 'BNE') and is_symbolic(args[-1]): return 2
    return 1


def assemble(source):
    # LI only accepts numerical constants: its expansion length is stable in pass 1.
    raw_lines = Path(source).read_text(encoding='utf-8').splitlines()
    labels, items = {}, []
    offsets = {'text': 0, 'data': 0}
    section = 'text'
    for number, raw in enumerate(raw_lines, 1):
        line = fields(raw)
        if not line: continue
        try:
            while ':' in line:
                match = re.match(r'^([A-Za-z_]\w*):', line)
                if not match: break
                symbol = match.group(1)
                if symbol in labels:
                    raise ValueError(f'Duplicate label {symbol}')
                labels[symbol] = offsets[section]
                line = line[match.end():].strip()
                if not line: break
            if not line: continue
            if line in ('.text', '.data'):
                section = line[1:]
                continue
            if line.startswith('.org'):
                offsets[section] = calc(line[4:].strip(), labels)
                continue
            if line.startswith('.word'):
                if section != 'data':
                    raise ValueError('.word belongs to .data')
                exprs = [x.strip() for x in line[5:].split(',')]
                items.append((section, offsets[section], 'WORD', exprs, number))
                offsets[section] += len(exprs)
                continue
            if section != 'text':
                raise ValueError('Code is only allowed in .text')
            op, args = parse_instruction(line)
            if op not in OP and op not in ('LI', 'MOV', 'NOP'):
                raise ValueError(f'Unknown instruction {op}')
            size = size_of(op, args, labels) if op != 'MOV' else 1
            items.append((section, offsets[section], op, args, number))
            offsets[section] += size
        except (ValueError, SyntaxError) as error:
            raise ValueError(f'{source}:{number}: {error}') from error

    rom = [0xD000] * ROM_SIZE
    ram = [0] * RAM_SIZE
    occupied_rom, occupied_ram = set(), set()
    listings = []
    for section, address, op, args, number in items:
        try:
            if op == 'WORD':
                for i, expr in enumerate(args):
                    a = address + i
                    if a < 0 or a >= RAM_SIZE or a in occupied_ram:
                        raise ValueError(f'Invalid/duplicate RAM address: {a}')
                    ram[a] = calc(expr, labels) & 0xFFFF
                    occupied_ram.add(a)
                continue
            if op == 'LI':
                operations = expand_li(args, labels)
            elif op == 'MOV':
                if len(args) != 2: raise ValueError('MOV Rd, Rs')
                operations = [('ADDI', [args[0], args[1], '0'])]
            elif op == 'NOP':
                operations = [('ADD', ['R0', 'R0', 'R0'])]
            elif op in ('BEQ', 'BNE') and is_symbolic(args[-1]):
                # Relocation-safe long branch: inverted short branch + absolute JMP.
                opposite = 'BNE' if op == 'BEQ' else 'BEQ'
                operations = [(opposite, [args[0], args[1], '1']),
                              ('JMP', [args[-1]])]
            else:
                operations = [(op, args)]
            for i, (mnemonic, operands) in enumerate(operations):
                a = address + i
                if a < 0 or a >= ROM_SIZE or a in occupied_rom:
                    raise ValueError(f'Invalid/duplicate ROM address: {a}')
                code = encode(mnemonic, operands, labels)
                rom[a] = code
                occupied_rom.add(a)
                listings.append((a, code, mnemonic, operands, number))
        except (ValueError, SyntaxError) as error:
            raise ValueError(f'{source}:{number}: {error}') from error
    return rom, ram, labels, listings


def encode(mnemonic, args, labels):
    opcode = OP[mnemonic]
    op = opcode << 12
    if mnemonic in ('ADD', 'SUB', 'AND', 'OR', 'XOR', 'SLT', 'COLLISION_CHK'):
        if len(args) != 3: raise ValueError(f'{mnemonic} Rd, Rs, Rt')
        return op | (register(args[0]) << 9) | (register(args[1]) << 6) | (register(args[2]) << 3)
    if mnemonic == 'NOT':
        if len(args) != 2: raise ValueError('NOT Rd, Rs')
        return op | (register(args[0]) << 9) | (register(args[1]) << 6)
    if mnemonic in ('ADDI', 'LW', 'SW', 'BEQ', 'BNE'):
        if len(args) != 3 and mnemonic in ('ADDI', 'BEQ', 'BNE'):
            raise ValueError(f'{mnemonic} needs 3 operands')
        if mnemonic in ('LW', 'SW'):
            if len(args) != 2: raise ValueError(f'{mnemonic} Rn, [Rbase+offset]')
            mem = re.fullmatch(r'\[\s*(R[0-7])\s*([+-]\s*[^\]]+)?\s*\]', args[1], re.I)
            if not mem: raise ValueError(f'Bad address: {args[1]}')
            reg_a, reg_b = register(args[0]), register(mem.group(1))
            imm = calc((mem.group(2) or '0').replace(' ', ''), labels)
        else:
            reg_a, reg_b = register(args[0]), register(args[1])
            imm = calc(args[2], labels)
        if not -32 <= imm <= 31:
            raise ValueError(f'6-bit signed immediate out of range: {imm}')
        return op | (reg_a << 9) | (reg_b << 6) | (imm & 63)
    if mnemonic == 'JMP':
        if len(args) != 1: raise ValueError('JMP address')
        addr = calc(args[0], labels)
        if not 0 <= addr < ROM_SIZE: raise ValueError(f'ROM jump address invalid: {addr}')
        return op | addr
    if mnemonic == 'LUI':
        if len(args) != 2: raise ValueError('LUI Rd, imm9')
        value = calc(args[1], labels)
        if not 0 <= value <= 511: raise ValueError('9-bit LUI immediate invalid')
        return op | register(args[0]) << 9 | value
    if mnemonic == 'HALT':
        if args: raise ValueError('HALT has no operands')
        return op
    raise ValueError(f'Unknown opcode {mnemonic}')


def write_outputs(source, name, directory):
    rom, ram, labels, listings = assemble(source)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f'{name}.rom.hex').write_text(''.join(f'{v:04X}\n' for v in rom))
    (directory / f'{name}.rom.bin').write_text(''.join(f'{v:016b}\n' for v in rom))
    (directory / f'{name}.ram.hex').write_text(''.join(f'{v:04X}\n' for v in ram))
    (directory / f'{name}.map.json').write_text(json.dumps(labels, ensure_ascii=False, indent=2))
    (directory / f'{name}.lst').write_text(''.join(
        f'{a:04X}: {code:04X}  {mnemonic:<14} {", ".join(operands):<30} ; line {line}\n'
        for a, code, mnemonic, operands, line in listings))
    print(f'{name}: {len(listings)} ROM words, {sum(x != 0 for x in ram)} nonzero RAM words')
    return rom, ram


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--name')
    parser.add_argument('--output-dir', type=Path, default=Path('build'))
    options = parser.parse_args()
    write_outputs(options.source, options.name or options.source.stem, options.output_dir)


if __name__ == '__main__':
    main()
