"""Generate balanced near-perfect Q6 matchings with two nonadjacent holes.

All coordinates are numbered from the least significant bit. The fixed pair of
holes is {0, 7} or {0, 31}. The orbit test includes the full stabilizer of this
unordered hole pair in the automorphism group of the cube.
"""
import argparse
import itertools
from pathlib import Path
import random

EVEN = [v for v in range(64) if v.bit_count() % 2 == 0]
NEIGHBORS = [[v ^ (1 << d) for d in range(6)] for v in range(64)]


def hole_stabilizer(b):
    for permutation in itertools.permutations(range(6)):
        image = [sum(1 << permutation[i] for i in range(6) if v >> i & 1)
                 for v in range(64)]
        if image[b] == b:
            for offset in (0, b):
                yield tuple(offset ^ w for w in image)


def matching(b, rng):
    neighbors = [lst.copy() for lst in NEIGHBORS]
    for lst in neighbors:
        rng.shuffle(lst)
    mate = {b: -1}

    def augment(v, visited):
        for w in neighbors[v]:
            if w == b or w in visited:
                continue
            visited.add(w)
            if w not in mate or augment(mate[w], visited):
                mate[w] = v
                return True
        return False

    order = EVEN[1:]
    rng.shuffle(order)
    if not all(augment(v, set()) for v in order):
        return None
    return tuple(sorted((v, w) for w, v in mate.items() if w != b))


def canonical(edges, group):
    return min(tuple(sorted(min(m[x], m[y]) * 64 + max(m[x], m[y])
                            for x, y in edges)) for m in group)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--per-distance', type=int, default=128)
    parser.add_argument('--seed', type=int, default=20261203)
    parser.add_argument('--output', type=Path, default=Path('instances.txt'))
    args = parser.parse_args()
    rng = random.Random(args.seed)
    with args.output.open('w') as stream:
        for b in (7, 31):
            group = list(hole_stabilizer(b))
            seen = set()
            attempts = 0
            while len(seen) < args.per_distance:
                attempts += 1
                edges = matching(b, rng)
                if edges is None:
                    continue
                counts = [0] * 6
                for x, y in edges:
                    counts[(x ^ y).bit_length() - 1] += 1
                if min(counts) < 4:
                    continue
                key = canonical(edges, group)
                if key in seen:
                    continue
                seen.add(key)
                packed = [64 * x + y for x, y in edges]
                print(0, b, *packed, file=stream)
            print(f'distance {b.bit_count()}: accepted {len(seen)} from {attempts} draws')


if __name__ == '__main__':
    main()
