#!/usr/bin/env python3
"""Execute Yosys generic synthesis if available. Does not fabricate Fmax."""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    if not shutil.which('yosys'):
        print('Yosys missing: synthesis report cannot be generated.', file=sys.stderr)
        return 2
    script = ('read_verilog ' + ' '.join(str(p) for p in sorted((ROOT / 'rtl').glob('*.v'))) +
              '; hierarchy -check -top soc_top; proc; opt; check; memory; opt; synth -top soc_top; stat')
    with (ROOT / 'build' / 'yosys_report.txt').open('w') as log:
        subprocess.run(['yosys', '-Q', '-p', script], stdout=log, stderr=subprocess.STDOUT,
                       cwd=ROOT, check=True)
    print('Synthesis log: build/yosys_report.txt')
    print('Fmax requires a device-specific timing flow; generic Yosys does not measure it.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
