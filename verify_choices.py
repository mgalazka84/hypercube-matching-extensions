#!/usr/bin/env python3
"""Check all label choices against the input masks of the exhaustive runs.

This is the combinatorial bookkeeping check. Use audit_extra.py and the
unmodified q6-proof/audit.py to regenerate and check the actual witnesses.
"""
from pathlib import Path
from itertools import permutations, combinations, product
from collections import Counter
import csv
import sys

ROOT = Path(__file__).resolve().parent
BASE = ROOT / 'q6-proof'
sys.path.insert(0, str(BASE))
from replay import verify_port_orbits


def require(ok, message):
    if not ok:
        raise ValueError(message)


def table(name):
    with name.open(newline='', encoding='ascii') as data:
        return list(csv.DictReader(data))


def labels(code):
    value = int(code, 16)
    require(f'{value:08x}' == code and value < 2**32, 'malformed mask')
    return frozenset(i for i in range(32) if value & (1 << i))


def encode(S):
    return f'{sum(1 << x for x in S):08x}'


def imbalance(S):
    return abs(sum((-1)**x.bit_count() for x in S))


def valid(S, T):
    require(1 <= len(S) <= 4 and not S & T, 'invalid prescribed or extra set')
    require(len(T) == imbalance(S) and not imbalance(S | T), 'nonminimal or unbalanced')


def stabilizer(S):
    for p in permutations(range(5)):
        a = [sum(((v >> i) & 1) << p[i] for i in range(5)) for v in range(32)]
        for t in range(32):
            if {a[x] ^ t for x in S} == S:
                yield [a[x] ^ t for x in range(32)]


def read_labels(field):
    xs = tuple(map(int, field.split()))
    require(len(set(xs)) == len(xs) and all(0 <= v < 32 for v in xs), 'invalid labels')
    return xs


def choices(S, row):
    d = imbalance(S)
    A, B = map(read_labels, [row['A'], row['B']])
    require(not set(A) & set(B), 'overlap of label groups')
    kind = row['type']
    if d == 4:
        common = set.intersection(*({x ^ (1 << i) for i in range(5)} for x in S))
        require(bool(common) == (kind == 'factor'), 'common-neighbor classification failed')
        if common:
            require(common == set(A), 'incorrect common neighbor')
    if kind == 'colors':
        require(d in (2, 3) and len(A) == d+1 and not B, 'bad color set')
        return [frozenset(c) for c in combinations(A, d)]
    require(d == 4, 'special assignment for d other than four')
    if kind == 'factor':
        require(len(A) == 1 and len(B) == 4, 'bad fixed color')
        return [frozenset(A + c) for c in combinations(B, 3)]
    if kind == 'split':
        require(len(A) == len(B) == 3, 'bad split')
        return [frozenset(x+y) for x, y in product(combinations(A, 2), combinations(B, 2))]
    raise ValueError('unknown assignment type')


def report_counts(rows):
    for column in ('labelled_maximal_matchings', 'representatives', 'path_covers'):
        values = [int(row[column]) for row in rows]
        require(values and min(values) > 0, 'bad counts')
        print('  ', column, sum(values))


def verify():
    port_rows = table(BASE / 'ports.csv')
    pairs = [(r['required'], r['extra']) for r in port_rows]
    require(len(pairs) == 59 and verify_port_orbits(pairs) == 41160, 'wrong set orbits')
    reference = table(BASE / 'audited.csv')
    require(pairs == [(r['required'], r['extra']) for r in reference], 'base table mismatch')
    extra = table(ROOT / 'additional.csv')
    inputs = pairs + [(r['required'], r['extra']) for r in extra]
    original = dict(pairs)
    used = set()
    for s, t in inputs:
        require(s in original, 'unrecognized representative')
        valid(labels(s), labels(t))
    assignments = table(ROOT / 'choices.csv')
    required = {s for s in original if imbalance(labels(s)) >= 2}
    require(len(assignments) == len(required) and {r['required'] for r in assignments} == required,
            'missing or repeated choice')
    total = 0
    for row in assignments:
        s = row['required']
        S = labels(s)
        group = list(stabilizer(S))
        seen = {}
        for u, t in inputs:
            if u != s:
                continue
            T = labels(t)
            for g in group:
                image = frozenset(g[x] for x in T)
                require(seen.get(image, t) == t, 'duplicate orbit of extra sets')
                seen[image] = t
        for T in choices(S, row):
            valid(S, T)
            require(T in seen, 'missing check for ' + s + '/' + encode(T))
            used.add((s, seen[T]))
            total += 1
    require(set(inputs)-set(pairs) <= used, 'unused additional row')
    print('Base cases, 59 orbits covering 41160 labeled sets')
    report_counts(reference)
    print('Additional cases,', len(extra), 'rows')
    report_counts(extra)
    print('Checked', total, 'label choices for', len(required), 'representatives.')
    print('Assignment types', dict(Counter(r['type'] for r in assignments)))
    print('Label checks passed. This step does not rerun the witness searches.')


if __name__ == '__main__':
    verify()
