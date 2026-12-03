#!/usr/bin/env python3
"""Solve independent path-cover queries with a binary edge model and cut separation."""
import argparse
import csv
import gzip
import itertools
import json
import random
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix


EDGES = sorted((u, u ^ (1 << d)) for u in range(32) for d in range(5)
               if u < (u ^ (1 << d)))
EDGE_ID = {edge: i for i, edge in enumerate(EDGES)}
INCIDENCE = csr_matrix(([1] * 160,
                        ([v for edge in EDGES for v in edge],
                         [i for i in range(80) for _ in range(2)])), shape=(32, 80))


def cube_neighbors(u):
    return [u ^ (1 << d) for d in range(5)]


def chosen_matchings(required):
    legal = [edge for edge in EDGES if not required.intersection(edge)]
    # Maximum bipartite matching by augmenting paths.
    right_to_left = {}
    def augment(left, visited):
        for right in cube_neighbors(left):
            if right in required or right in visited:
                continue
            visited.add(right)
            if right not in right_to_left or augment(right_to_left[right], visited):
                right_to_left[right] = left
                return True
        return False

    for left in range(32):
        if left.bit_count() % 2 == 0 and left not in required:
            augment(left, set())
    maximum = sorted(tuple(sorted((left, right))) for right, left in right_to_left.items())

    # Every greedy pass yields an inclusion-maximal matching. Prefer a sparse one.
    mask = sum(1 << x for x in required)
    rng = random.Random(20261203 + mask)
    sparse = maximum
    for _ in range(96):
        rng.shuffle(legal)
        used, candidate = set(), []
        for u, v in legal:
            if u not in used and v not in used:
                candidate.append((u, v))
                used.update((u, v))
        candidate.sort()
        if (len(candidate), candidate) < (len(sparse), sparse):
            sparse = candidate
    if len(sparse) >= len(maximum):
        raise ValueError("the two selected matchings must differ in cardinality")
    return [('maximum', maximum), ('sparse_maximal', sparse)]


def all_pairings(vertices):
    if not vertices:
        yield []
        return
    first = vertices[0]
    for i in range(1, len(vertices)):
        for tail in all_pairings(vertices[1:i] + vertices[i + 1:]):
            yield [(first, vertices[i]), *tail]


def components(edges):
    neighbors = [set() for _ in range(32)]
    for left, right in edges:
        neighbors[left].add(right)
        neighbors[right].add(left)
    unseen = set(range(32))
    result = []
    while unseen:
        start = min(unseen)
        unseen.remove(start)
        component, stack = {start}, [start]
        while stack:
            for v in neighbors[stack.pop()]:
                if v in unseen:
                    unseen.remove(v)
                    component.add(v)
                    stack.append(v)
        result.append(component)
    return result


def solve_query(ports, matching, pairing, seed):
    # Physical cube edges are the only variables. Virtual edges are fixed.
    target = np.array([1 if v in ports else 2 for v in range(32)])
    low = np.zeros(80)
    for edge in matching:
        low[EDGE_ID[edge]] = 1
    constraints = [LinearConstraint(INCIDENCE, target, target)]
    lower_bounds = Bounds(low, 1)
    rng = np.random.default_rng(seed)
    objective = rng.permutation(80) + 1
    while True:
        result = milp(objective, integrality=np.ones(80), bounds=lower_bounds,
                      constraints=constraints)
        if result.status == 2:
            return None
        if not result.success:
            raise RuntimeError(result.message)
        physical = [edge for edge, value in zip(EDGES, result.x) if value > .5]
        parts = components(physical + pairing)
        if len(parts) == 1:
            return format(sum(1 << EDGE_ID[e] for e in physical), '020x')

        # None of the auxiliary pairing edges crosses a component of this
        # candidate. A Hamilton cycle must leave each such proper component
        # on at least two physical edges.
        for part in parts:
            boundary = [int((u in part) != (v in part)) for u, v in EDGES]
            constraints.append(LinearConstraint(csr_matrix([boundary]), 2, np.inf))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ports', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    with args.ports.open() as stream:
        table = list(csv.DictReader(stream))

    # Negative control: three even endpoints and one odd cannot be the ends
    # of a spanning path cover of the bipartite cube.
    impossible = {0, 3, 5, 1}
    if solve_query(impossible, [], [(0, 3), (1, 5)], 19) is not None:
        raise RuntimeError('unbalanced control unexpectedly feasible')

    output = dict(format='Q5-edge-model-v1', rows=[])
    query_count = 0
    for row in table:
        required_mask = int(row['required'], 16)
        extra_mask = int(row['extra'], 16)
        required = {v for v in range(32) if (required_mask >> v) & 1}
        ports = {v for v in range(32) if ((required_mask | extra_mask) >> v) & 1}
        entry = dict(required=row['required'], extra=row['extra'], samples=[])
        for name, matching in chosen_matchings(required):
            sample = dict(kind=name, matching=matching, queries=[])
            for pairing in all_pairings(sorted(ports)):
                witness = solve_query(ports, matching, pairing, 20261203 + query_count)
                if witness is None:
                    raise RuntimeError(f'unresolved: {row} {matching} {pairing}')
                sample['queries'].append([pairing, witness])
                query_count += 1
            entry['samples'].append(sample)
        output['rows'].append(entry)
    raw = json.dumps(output, separators=(',', ':')).encode('ascii')
    with args.output.open('wb') as stream:
        stream.write(gzip.compress(raw, compresslevel=9, mtime=0))
    print(f'{len(table)} port configurations; {2 * len(table)} matchings; '
          f'{query_count} separately solved queries; unbalanced control infeasible')


if __name__ == '__main__':
    main()
