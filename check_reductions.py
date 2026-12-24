#!/usr/bin/env python3
"""Check the small examples and the local parity calculation, without using the generator.

These tests do not assume or prove the cycle-existence theorem of Ren et al.
They are independent of the exhaustive runs for Lemmas 2.1 and 3.2.
"""
from collections import Counter
from itertools import combinations, product

def require(condition, msg):
    if not condition:
        raise ValueError(msg)

def adjacent(i,j):
    return (i^j).bit_count()==1

def edge(u,v):
    return tuple(sorted((u,v)))

def holes(pairs):
    ends=[x for e in pairs for x in e]
    require(len(ends)==len(set(ends)), "pairs are not disjoint")
    return tuple(16-sum(v.bit_count()%2==i for v in ends) for i in [0,1])

def check_parity():
    """Enumerate all d=1 choices with |S| in {1,3}.

    Other internal edges avoid the displayed vertices and contribute one
    vertex of each parity, so only the possible edge at the extra label
    has to be represented to test the difference of the counts.
    """
    sides=[[v for v in range(32) if v.bit_count()%2==i] for i in (0,1)]
    total=Counter()
    for m in (1,2):
        for e,o in product(combinations(sides[0],m),combinations(sides[1],m)):
            U=set(e+o)
            for t in U:
                S=U-{t}
                for s in S:
                    rest=[tuple(S-{s})] if m==2 else []
                    require(holes(rest+[(s,t)])==(16-m,16-m),"free case")
                    total['free']+=1
                    for i in range(5):
                        w=t^(1<<i)
                        if w in S:
                            continue
                        k=t.bit_count()%2
                        h=holes(rest+[(s,w)])
                        require(t not in {s,w} and h[k]-h[1-k]==2,"suppression")
                        total['covered']+=1
    print("Parity check, all local d=1 configurations",dict(total))

def check_cycle_example():
    D={(0,3),(1,13)}
    require(holes([(0,3)])==(14,16),"unbalanced partial pairing")
    require(holes(D)==(14,14),"balanced full pairing")
    require(holes([(0,3),(5,13)])==(13,15),"majority omission")
    order=[13,1,5,4,12,8,9,11,3,0,2,10,14,6,7,15,
           31,23,19,27,25,17,21,20,16,18,22,30,26,24,28,29]
    def check(order,universe,aux):
        require(len(order)==len(universe) and set(order)==universe,"vertices")
        pairs={edge(a,b) for a,b in zip(order,order[1:]+order[:1])}
        require(aux<=pairs and all(adjacent(a,b) for a,b in pairs-aux),"edges")
        return pairs
    short=check(order[:1]+order[2:],set(range(32))-{1},{(0,3),(5,13)})
    full=check(order,set(range(32)),D)
    require(full==short-{(5,13)}|{(1,13),(1,5)},"expansion")
    require((1,5) in full-D and len(full-D)==30,"retained matching")
    print("One cover works both for L empty and for L consisting of edge 1-5.")

def check_paths():
    """Build and check the path-base example for r=2,...,16."""
    gray=[i^(i>>1) for i in range(32)]
    for r in range(2,17):
        n=2*r
        E={edge(32*i+a,32*i+b) for i in range(n)
           for a,b in zip(gray,gray[1:]+gray[:1])}
        for i in range(n-1):
            t=2*(i%2)
            for j in (i,i+1):
                E.remove((32*j+t,32*j+t+1))
            for s in (t,t+1):
                E.add((32*i+s,32*(i+1)+s))
        adj=[set() for _ in range(32*n)]
        ext=set()
        for u,v in E:
            i,a=divmod(u,32)
            j,b=divmod(v,32)
            if i==j:
                require(adjacent(a,b),"noncube edge")
            else:
                require(i+1==j and a==b,"interfiber edge")
                ext.add((i,a))
            adj[u].add(v)
            adj[v].add(u)
        require(len(ext)==4*r-2,"external count")
        require(all((i,a) in ext for i in range(0,n,2) for a in (0,1)),"prescribed")
        require(all(len(N)==2 for N in adj),"degrees")
        seen=set()
        todo=[0]
        while todo:
            u=todo.pop()
            if u not in seen:
                seen.add(u)
                todo.extend(adj[u]-seen)
        require(len(seen)==32*n,"connectivity")
    print("Path bases P_4 through P_32 (even orders) verified.")

if __name__=="__main__":
    check_parity()
    check_cycle_example()
    check_paths()
