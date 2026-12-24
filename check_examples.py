#!/usr/bin/env python3
"""Check the article's finite examples independently of the exhaustive programs."""
from pathlib import Path
from itertools import combinations
from collections import Counter
import json


def require(result):
    if not result:
        raise ValueError('example check failed')


def edge(a, b):
    return min(a, b), max(a, b)


def nbr(x):
    return {x ^ (1 << i) for i in range(5)}


def matching(L, S):
    covered = {v for e in L for v in e}
    require(not S & covered and len(covered) == 2*len(L))
    require(all(b in nbr(a) for a, b in L))
    return covered


def examples():
    # An inadmissible balanced choice.
    S, T = {3,5,6,9}, {1,2,4,8}
    require(0 not in S | T and not S & T)
    require(all(not s.bit_count() % 2 for s in S))
    require(all(t.bit_count() % 2 for t in T))
    L = [(t, t+16) for t in T]
    require(T <= matching(L,S) and nbr(0) - T == {16})
    # The omission example in the comparison with the report by Ren et al.
    S, T = {0,3,5,6}, {1,2,4,7}
    L = [(10,2),(12,8),(15,7),(17,1),(18,16),(20,4),
         (23,19),(24,25),(27,11),(29,13),(30,14)]
    covered = matching(L,S)
    free = set(range(32)) - S - covered
    require(T <= covered and free == {9,21,22,26,28,31})
    require(all(not free & nbr(a) for a in free))
    require(sum(v.bit_count()%2 for v in free) == 5)
    # Gray order and the two deleted pairs.
    cycle = [j ^ (j//2) for j in range(32)]
    require(len(set(cycle)) == 32)
    edges = {edge(a,b) for a,b in zip(cycle,cycle[1:]+cycle[:1])}
    require(all(b in nbr(a) for a,b in edges))
    require({(0,1),(2,3),(1,3),(6,7)} <= edges)
    # The two panels of the path-cover figure use the same cut labels.
    # Swapping the two low bits changes the second endpoint pairing.
    def swap(x):
        return (x & ~3) | ((x & 1) << 1) | ((x & 2) >> 1)

    def components(vertices, pairs):
        adj = {v: set() for v in range(vertices)}
        for a,b in pairs:
            adj[a].add(b)
            adj[b].add(a)
        unseen, groups = set(adj), []
        while unseen:
            group, stack = set(), [min(unseen)]
            while stack:
                x = stack.pop()
                if x in unseen:
                    unseen.remove(x)
                    group.add(x)
                    stack.extend(adj[x])
            groups.append(group)
        return groups, [len(adj[v]) for v in range(vertices)]

    P = edges - {(0,1),(2,3)}
    Q = {edge(swap(a),swap(b)) for a,b in P}
    for cover, expected in ((P,{(0,2),(1,3)}),(Q,{(0,1),(2,3)})):
        groups, degrees = components(32,cover)
        require(len(cover)==30 and all(b in nbr(a) for a,b in cover))
        require(degrees==[1]*4+[2]*28)
        require({tuple(sorted(g & set(range(4)))) for g in groups}==expected)
    for lower, count in ((P,2),(Q,1)):
        union = P | {(a+32,b+32) for a,b in lower} | {(s,s+32) for s in range(4)}
        parts, deg = components(64,union)
        require(len(parts)==count and deg==[2]*64 and (6,7) in union)
    print('Two halves on 64 vertices checked: equal pairings give two cycles, different pairings give one.')
    # Six fibers on triangles uvw and zxy, numbered 0,1,2 and 3,4,5.
    route = json.loads(Path(__file__).with_name('triangles.json').read_text())['order']
    require(len(route) == 192 and set(route) == set(range(192)))
    F = {(0,1),(2,3),(4,5)}
    R = {(0,1,4),(1,2,8),(0,2,16),(4,5,4),(3,5,8),(3,4,16)}
    G = F | {(x,y) for x,y,_ in R}
    perfect = [set(p) for p in combinations(G,3) if len({v for e in p for v in e}) == 6]
    require(perfect == [F])
    required = R | {(x,y,k) for x,y in F for k in (0,3)}
    internal, external = set(), []
    for a,b in zip(route,route[1:]+route[:1]):
        x,s = divmod(a,32)
        y,t = divmod(b,32)
        if x == y:
            require(t in nbr(s))
            internal.add((x,*edge(s,t)))
        else:
            require(s == t and edge(x,y) in G)
            external.append((*edge(x,y),s))
    require(Counter(external) == Counter(required) and len(external)==12)
    L = [(i,i^2) for i in range(32) if i < (i^2) and i not in (0,1)]
    require(len(L)==14 and {4,8,16} <= matching(L, {0,3}))
    require(all((x,a,b) in internal for x in range(6) for a,b in L))
    print('All examples passed. The two triangles use 192 vertices and 12 external edges.')


if __name__ == '__main__':
    examples()
