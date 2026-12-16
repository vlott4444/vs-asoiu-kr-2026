#!/usr/bin/env python3
"""Compile and execute all real Verilog benches with Icarus, fail on any error."""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCHES = ('mmio', 'isa', 'sort', 'elevator', 'pong')


def main():
    if not shutil.which('iverilog') or not shutil.which('vvp'):
        print('Icarus Verilog is not installed. Install iverilog and rerun.', file=sys.stderr)
        return 2
    (ROOT / 'waveforms').mkdir(exist_ok=True)
    (ROOT / 'build').mkdir(exist_ok=True)
    for name in BENCHES:
        exe = ROOT / 'build' / f'tb_{name}.vvp'
        cmd = ['iverilog', '-g2012', '-Wall', '-s', f'tb_{name}', '-o', str(exe)]
        cmd.extend(str(p) for p in sorted((ROOT / 'rtl').glob('*.v')))
        cmd.append(str(ROOT / 'tests' / f'tb_{name}.v'))
        print(' '.join(cmd), flush=True)
        subprocess.run(cmd, check=True, cwd=ROOT)
        subprocess.run(['vvp', str(exe)], check=True, cwd=ROOT)
    print('All five RTL benches passed.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
