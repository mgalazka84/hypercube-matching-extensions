#!/usr/bin/env python3
"""Reconstruct the auxiliary port choices from the required sets in ports.csv.

The input supplies a labelled orbit representative S in the first column.
This script makes the original tie breaks explicit and checks the second
column. The universal verification of the resulting choices is independent
of these selection rules (audit.py).
"""
import argparse
import csv
import itertools
from pathlib import Path

ALTERNATE_FOUR_SETS = {0x69, 0x229, 0x429, 0x01000029, 0x9009}

def mask(labels):
    return sum(1 << x for x in labels)

def stabilizer(s):
    group = []
    for order in itertools.permutations(range(5)):
        permuted = [sum(((v >> i) & 1) << j for i, j in enumerate(order)) for v in range(32)]
        for t in s:  # Every listed S contains label zero.
            image = [x ^ t for x in permuted]
            if {image[v] for v in s} == set(s):
                group.append(image)
    return group

def choose(s):
    even = sum(v.bit_count() % 2 == 0 for v in s)
    odd = len(s) - even
    if even == odd:
        return ()
    if even == 0 or odd == 0:
        if len(s) == 2 or mask(s) in ALTERNATE_FOUR_SETS:
            delta = 1
        else:
            delta = 31
        return tuple(sorted(x ^ delta for x in s))
    missing_parity = int(even > odd)
    available = [v for v in range(32) if v not in s and v.bit_count() % 2 == missing_parity]
    group = stabilizer(s)
    def score(r):
        members = frozenset(r)
        fixed = sum(frozenset(f[v] for v in r) == members for f in group)
        if len(r) == 1:
            return (-fixed, sum((r[0] ^ x).bit_count() for x in s), r)
        distance = (r[0] ^ r[1]).bit_count()
        antipodes = sum(31 ^ x in s for x in r)
        return (-fixed, -distance, -antipodes, r)
    return min(itertools.combinations(available, abs(even - odd)), key=score)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ports', nargs='?', default=Path(__file__).with_name('ports.csv'), type=Path)
    args = parser.parse_args()
    with args.ports.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        s = tuple(i for i in range(32) if int(row['required'], 16) >> i & 1)
        if 0 not in s:
            raise ValueError(f'expected a representative containing 0: {s}')
        selected = mask(choose(s))
        if selected != int(row['extra'], 16):
            raise ValueError(f"mismatch for {row['required']}: computed {selected:08x}, expected {row['extra']}")
    print(f'Reconstructed auxiliary masks for all {len(rows)} rows.')

if __name__ == '__main__':
    main()
