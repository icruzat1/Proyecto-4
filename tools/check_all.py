#!/usr/bin/env python3
"""Run quick checks or the complete pre-FPGA regression; never programs hardware."""
import argparse
from pathlib import Path
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true')
    args = parser.parse_args()
    def run(*parts):
        print('RUN', sys.executable, *parts, flush=True)
        subprocess.run([sys.executable, *parts], cwd=ROOT, check=True)
    for directory in ('strategy', 'tools'):
        run('-m', 'unittest', 'discover', '-s', directory, '-p', 'test_*.py', '-v')
    run('tools/test_hardware.py')
    run('tools/test_protocol.py')
    for variant in ('baseline', 'shift', 'window'):
        run('tools/emulate.py', '--variant', variant, '--stress', '--output', f'build/isa_{variant}.json')
        run('tools/project.py', 'sim', '--variant', variant, '--ticks', '100', '--tag', 'smoke')
        if args.full:
            run('tools/project.py', 'sim', '--variant', variant, '--tag', 'verified', '--archive')
            run('tools/project.py', 'sim', '--variant', variant, '--series', 'tb/stress.csv',
                '--ticks', '1024', '--tag', 'stress', '--archive')
            for period in ('1000000', '10000000'):
                run('tools/project.py', 'sim', '--variant', variant, '--ticks', '5',
                    '--period-ns', period, '--tag', 'period_' + period, '--archive')
            run('tools/project.py', 'build', '--variant', variant, '--archive')
    if args.full:
        run('tools/analyze.py')
    print('PASS requested regression. No board was programmed.')

if __name__ == '__main__':
    main()
