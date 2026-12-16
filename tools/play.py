#!/usr/bin/env python3
"""Launch the actual Verilog simulation with interactive pygame input."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ('pong', 'elevator'):
        print('Usage: python tools/play.py pong|elevator')
        return 2
    mode = sys.argv[1]
    try:
        from cocotb_tools.runner import get_runner
    except ImportError:
        try:
            from cocotb.runner import get_runner
        except ImportError:
            print('Install dependencies: python -m pip install cocotb pygame', file=sys.stderr)
            return 2
    os.environ['SOC_MODE'] = mode
    os.environ['PYTHONPATH'] = str(ROOT / 'tools') + os.pathsep + os.environ.get('PYTHONPATH', '')
    simulator = get_runner('icarus')
    sources = sorted((ROOT / 'rtl').glob('*.v')) + [ROOT / 'tests' / f'tb_interactive_{mode}.v']
    simulator.build(
        sources=sources,
        hdl_toplevel='tb_interactive',
        build_dir=ROOT / 'build' / f'interactive_{mode}',
        build_args=['-g2012'],
        always=True,
    )
    # The firmware paths in RTL are relative to the project root.
    simulator.test(hdl_toplevel='tb_interactive', test_module='interactive', test_dir=ROOT)
    return 0


if __name__ == '__main__':
    sys.exit(main())
