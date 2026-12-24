#!/usr/bin/env python3
"""Regenerate the additional streams with the unmodified archived programs."""
import argparse
import os
import subprocess as sp
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from verify_choices import BASE, ROOT, table, verify, require
from audit import build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--compiler', default=os.environ.get('CXX', 'c++'))
    parser.add_argument('--row', type=int, help='check only this additional row, counting from 1')
    args = parser.parse_args()
    require(args.jobs >= 1, 'jobs must be positive')
    verify()
    rows = table(ROOT / 'additional.csv')
    if args.row is not None:
        require(1 <= args.row <= len(rows), 'invalid row')
        rows = [rows[args.row - 1]]
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)
        census = path/'census.txt'
        count = build(path, 'count_maximal', args.compiler, 'c++20')
        generate = build(path, 'verify_interface', args.compiler, 'c++17')
        check = build(path, 'check_stream', args.compiler, 'c++17')
        masks = sorted({row['required'] for row in rows})
        old = (BASE/'census.txt').read_text(encoding='ascii').splitlines()
        saved = {line.split()[0]: line for line in old}
        received = sp.check_output([count, *masks], text=True)
        require(received.splitlines() == [saved[s] for s in masks], 'census differs')
        census.write_text(received, encoding='ascii')

        def run(row):
            s, t = row['required'], row['extra']
            fields = ('labelled_maximal_matchings', 'representatives', 'path_covers')
            expected = [s, t] + [row[f] for f in fields]
            with tempfile.TemporaryFile() as err:
                with sp.Popen([generate, s, t, '--emit'], stdout=sp.PIPE, stderr=err) as generator:
                    try:
                        result = sp.run([check, s, t, census], stdin=generator.stdout,
                                        text=True, capture_output=True)
                    finally:
                        generator.stdout.close()
                    code = generator.wait()
                err.seek(0)
                data = err.read().decode('ascii').strip()
            require(not code and not result.returncode, f'{s}/{t}: {data} {result.stderr}')
            require(result.stdout.strip().split(',') == expected, 'checker counts differ')
            emit = data.split(',')
            require(len(emit) == 7 and emit[:2]+emit[4:] == expected, 'generator counts differ')
            print(result.stdout.strip(), flush=True)

        with ThreadPoolExecutor(args.jobs) as pool:
            list(pool.map(run, rows))
    print('Independent streaming checks passed for', len(rows), 'additional rows.')


if __name__ == '__main__':
    main()
