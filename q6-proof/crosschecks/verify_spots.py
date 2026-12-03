#!/usr/bin/env python3
"""Check positive witnesses by tracing physical paths and their endpoint pairing."""
import argparse
import collections
import csv
import gzip
import itertools
import json
import math
from pathlib import Path


VERTICES = set(range(32))
EDGES = [edge for edge in itertools.combinations(range(32), 2)
         if (edge[0] ^ edge[1]).bit_count() == 1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def vertices_of_mask(mask_text):
    mask = int(mask_text, 16)
    require(0 <= mask < 1 << 32, 'invalid vertex mask')
    return {i for i in VERTICES if (mask >> i) & 1}


def check_matching(data, required, kind):
    matching = {tuple(edge) for edge in data}
    require(len(matching) == len(data), 'repeated matching edge')
    require(matching <= set(EDGES), 'matching contains a noncube edge')
    covered = {v for edge in matching for v in edge}
    require(len(covered) == 2 * len(matching), 'edges do not form a matching')
    require(not (covered & required), 'matching meets required cut labels')
    residual = VERTICES - required - covered
    require(all((u not in residual or v not in residual) for u, v in EDGES),
            'matching not inclusion-maximal on allowed vertices')
    if kind == 'maximum':
        left = sum(v.bit_count() % 2 == 0 for v in VERTICES - required)
        right = 32 - len(required) - left
        require(len(matching) == min(left, right),
                'matching failed to saturate the smaller parity class')
    return matching


def check_path_cover(edge_mask, ports, matching):
    bits = int(edge_mask, 16)
    require(len(edge_mask) == 20 and 0 <= bits < (1 << len(EDGES)), 'invalid cube-edge mask')
    physical = {edge for i, edge in enumerate(EDGES) if (bits >> i) & 1}
    require(matching <= physical, 'path cover omits an internal matching edge')
    neighbors = {v: set() for v in VERTICES}
    for u, v in physical:
        neighbors[u].add(v)
        neighbors[v].add(u)
    require(all(len(neighbors[v]) == (1 if v in ports else 2) for v in VERTICES),
            'incorrect degree in path cover')

    endpoint_pairing = {}
    seen = set()
    for start in sorted(ports):
        if start in seen:
            continue
        seen.add(start)
        previous, current = start, next(iter(neighbors[start]))
        while current not in ports:
            require(current not in seen, 'path repeated a vertex')
            seen.add(current)
            successors = neighbors[current] - {previous}
            require(len(successors) == 1, 'ambiguous path successor')
            previous, current = current, next(iter(successors))
        require(current not in seen, 'paths meet one another')
        seen.add(current)
        endpoint_pairing[start], endpoint_pairing[current] = current, start
    require(seen == VERTICES, 'path cover leaves an isolated cycle')
    return endpoint_pairing


def check_pairing(data, ports, internal):
    external = {}
    for pair in data:
        require(len(pair) == 2, 'invalid pair')
        u, v = pair
        require(u != v and u not in external and v not in external, 'endpoints repeat')
        external[u], external[v] = v, u
    require(set(external) == ports, 'external pairing does not cover the ports')
    start = min(ports)
    current = start
    seen = set()
    while current not in seen:
        seen.update((current, internal[current]))
        current = external[internal[current]]
    require(current == start and seen == ports, 'pairings are not compatible')
    return tuple(sorted(tuple(sorted(pair)) for pair in data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ports', type=Path)
    parser.add_argument('witnesses', type=Path)
    parser.add_argument('--check', type=Path, help='compare with saved summary JSON')
    args = parser.parse_args()
    with args.ports.open() as stream:
        port_rows = list(csv.DictReader(stream))
    data = json.loads(gzip.decompress(args.witnesses.read_bytes()))
    require(data['format'] == 'Q5-edge-model-v1', 'unknown witness format')
    expect = {(int(row['required'], 16), int(row['extra'], 16)) for row in port_rows}
    require(len(expect) == len(port_rows), 'duplicate port table row')
    all_rows = set()
    counts_by_s = collections.Counter()
    counts_by_u = collections.Counter()
    queries_by_s = collections.Counter()
    queries_by_u = collections.Counter()
    size_by_kind = collections.defaultdict(list)
    for row in data['rows']:
        key = (int(row['required'], 16), int(row['extra'], 16))
        require(key in expect and key not in all_rows, 'incorrect port configuration')
        all_rows.add(key)
        required = vertices_of_mask(row['required'])
        ports = required | vertices_of_mask(row['extra'])
        counts_by_s[len(required)] += 1
        counts_by_u[len(ports)] += 1
        samples = row['samples']
        require(len(samples) == 2 and {s['kind'] for s in samples} == {'maximum','sparse_maximal'},
                'expected two different matching choices')
        require(len({len(s['matching']) for s in samples}) == 2, 'matching sizes coincide')
        for sample in samples:
            matching = check_matching(sample['matching'], required, sample['kind'])
            size_by_kind[sample['kind']].append(len(matching))
            observed = set()
            for external, edge_mask in sample['queries']:
                actual = check_path_cover(edge_mask, ports, matching)
                pairing = check_pairing(external, ports, actual)
                require(pairing not in observed, 'duplicate external pairing')
                observed.add(pairing)
            expected_count = math.prod(range(1, len(ports), 2))
            require(len(observed) == expected_count, 'a possible pairing was omitted')
            queries_by_s[len(required)] += len(observed)
            queries_by_u[len(ports)] += len(observed)
    require(all_rows == expect, 'not all tabulated configurations covered')

    def keyed(counts):
        return {str(k): v for k, v in sorted(counts.items())}
    result = dict(port_configurations=len(all_rows), matchings=2 * len(all_rows),
                  queries=sum(queries_by_s.values()), rows_by_required_ports=keyed(counts_by_s),
                  rows_by_total_ports=keyed(counts_by_u), queries_by_required_ports=keyed(queries_by_s),
                  queries_by_total_ports=keyed(queries_by_u),
                  matching_size_ranges={kind: [min(sizes),max(sizes)] for kind,sizes in sorted(size_by_kind.items())})
    if args.check:
        require(json.loads(args.check.read_text()) == result, 'summary differs from saved result')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
