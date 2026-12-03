#!/usr/bin/env python3
"""Count orbits of port sets in Q5, without constructing representatives."""
import argparse
import collections
import itertools
import json
import math
from pathlib import Path


def fixed_subsets(vertex_map):
    """Coefficients of the fixed-set polynomial, truncated after degree four."""
    visited = set()
    coefficients = {(0, 0): 1}
    for start in range(32):
        if start in visited:
            continue
        evens = odds = 0
        v = start
        while v not in visited:
            visited.add(v)
            if v.bit_count() % 2:
                odds += 1
            else:
                evens += 1
            v = vertex_map[v]
        if evens + odds <= 4:
            new = dict(coefficients)
            for (e, o), count in coefficients.items():
                target = (e + evens, o + odds)
                if sum(target) <= 4:
                    new[target] = new.get(target, 0) + count
            coefficients = new
    return coefficients


def compute():
    fixed_sum = collections.Counter()
    group_size = 0
    for permutation in itertools.permutations(range(5)):
        images = [sum(((v >> j) & 1) << permutation[j] for j in range(5))
                  for v in range(32)]
        for translation in range(32):
            vertex_map = [image ^ translation for image in images]
            group_size += 1
            for (e, o), count in fixed_subsets(vertex_map).items():
                size, minor = e + o, min(e, o)
                if size in (3, 4) or (size, minor) == (2, 0):
                    fixed_sum[size, minor] += count
    rows = []
    for (size, minor), total in sorted(fixed_sum.items()):
        orbits, remainder = divmod(total, group_size)
        if remainder:
            raise ValueError("Burnside numerator is not divisible by the group order")
        major = size - minor
        labelled = math.comb(16, minor) * math.comb(16, major)
        if minor != major:
            labelled *= 2
        rows.append(dict(size=size, minority=minor, labelled=labelled,
                         fixed_sum=total, orbits=orbits))
    return dict(group_order=group_size, rows=rows,
                labelled_port_sets=sum(row['labelled'] for row in rows),
                port_orbits=sum(row['orbits'] for row in rows))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', type=Path, help='compare with saved JSON')
    args = parser.parse_args()
    result = compute()
    if args.check and json.loads(args.check.read_text()) != result:
        raise SystemExit('Saved Burnside result differs')
    print(json.dumps(result, indent=2))
