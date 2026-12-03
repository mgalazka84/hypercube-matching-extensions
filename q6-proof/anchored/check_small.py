#!/usr/bin/env python3
"""Exhaustively check anchored hypercube Hamilton paths for d = 2, 3, 4."""

from collections import Counter
import hashlib


def check_dimension(dimension):
    order = 1 << dimension
    vertices = range(order)
    neighbors = [tuple(x ^ (1 << k) for k in range(dimension)) for x in vertices]
    edges = [(x, y) for x in vertices for y in neighbors[x] if x < y]
    edge_number = {edge: i for i, edge in enumerate(edges)}

    def edge_bit(x, y):
        return 1 << edge_number[(min(x, y), max(x, y))]

    terminals = [x for x in vertices if x.bit_count() % 2]
    witnesses = []
    paths_with_edge = [0] * len(edges)
    paths_ending_at = [0] * order
    path = [0]

    def enumerate_paths(visited):
        if len(path) == order:
            path_id = len(witnesses)
            record = bytes(path)
            assert len(set(record)) == order and record[0] == 0
            assert all((u ^ v).bit_count() == 1 for u, v in zip(record, record[1:]))
            path_bit = 1 << path_id
            paths_ending_at[record[-1]] |= path_bit
            path_edges = 0
            for u, v in zip(record, record[1:]):
                i = edge_number[(min(u, v), max(u, v))]
                path_edges |= 1 << i
                paths_with_edge[i] |= path_bit
            witnesses.append((record, path_edges))
            return
        for other in neighbors[path[-1]]:
            if not (visited >> other) & 1:
                path.append(other)
                enumerate_paths(visited | (1 << other))
                path.pop()

    enumerate_paths(1)
    digest = hashlib.sha256()
    stats = Counter()
    mask_bytes = (len(edges) + 7) // 8

    def enumerate_matchings(available, matching, covered, compatible_paths):
        if not available:
            stats["matchings"] += 1
            for target in terminals:
                candidates = compatible_paths & paths_ending_at[target]
                if not candidates:
                    raise RuntimeError(f"No path for d={dimension}, M={matching:x}, v={target}")
                index = (candidates & -candidates).bit_length() - 1
                record, path_edges = witnesses[index]
                if matching & ~path_edges or record[-1] != target:
                    raise RuntimeError("Invalid selected path")
                digest.update(matching.to_bytes(mask_bytes, "little"))
                digest.update(record)
                stats["queries"] += 1
                stats["covered_targets"] += (covered >> target) & 1
            return
        vertex = (available & -available).bit_length() - 1
        remaining = available ^ (1 << vertex)
        enumerate_matchings(remaining, matching, covered, compatible_paths)
        for other in neighbors[vertex]:
            if (remaining >> other) & 1:
                edge = edge_bit(vertex, other)
                enumerate_matchings(remaining ^ (1 << other), matching | edge,
                                    covered | (1 << vertex) | (1 << other),
                                    compatible_paths & paths_with_edge[edge.bit_length() - 1])

    # The prescribed matching avoids the anchor 0, including its incident edges.
    enumerate_matchings((1 << order) - 2, 0, 0, (1 << len(witnesses)) - 1)
    assert stats["queries"] == len(terminals) * stats["matchings"]
    return (dimension, len(witnesses), stats["matchings"], stats["queries"],
            stats["covered_targets"], digest.hexdigest())


if __name__ == "__main__":
    print("dimension,paths_from_0,matchings_avoiding_0,queries,covered_target_queries,sha256")
    for d in (2, 3, 4):
        print(",".join(map(str, check_dimension(d))))
