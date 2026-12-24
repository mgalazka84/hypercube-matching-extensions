#!/usr/bin/env python3
"""Stand-alone Python audit of additional.csv row 37 (d=4, eight endpoints).

The only C++ program used is the generator. The checker below independently
counts maximal matchings by the set of uncovered even vertices, constructs
the group, verifies the orbit inventory, checks each path cover and tests
each of the 105 outside pairings. No compiled checker or census file is read.
"""
from collections import Counter
from itertools import permutations
from pathlib import Path
import os
import subprocess as sp
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent
S={0,3,5,6}
T={1,2,25,26}
U=S|T
V=set(range(32))
N=[{x^(1<<i) for i in range(5)} for x in range(32)]

def require(ok,why):
    if not ok:
        raise ValueError(why)

def count_by_holes():
    # Declare the exact uncovered even set H first. Every other even vertex
    # must be matched. Maximality holds iff its odd image contains N(H).
    evens=sorted(v for v in V-S if v.bit_count()%2==0)
    ans=Counter()
    for b in range(1<<len(evens)):
        H={v for i,v in enumerate(evens) if b>>i&1}
        need=sum(1<<u for u in set().union(*(N[v] for v in H)))
        k=len(evens)-len(H)
        if need.bit_count()>k:
            continue
        states={0:1}
        for j,v in enumerate(sorted(set(evens)-H)):
            nxt=Counter()
            for mask,n in states.items():
                for w in N[v]:
                    image=mask|(1<<w)
                    if image!=mask and (need & ~image).bit_count()<=k-1-j:
                        nxt[image]+=n
            states=nxt
        if states:
            ans[k]+=sum(states.values())
    return ans

def group():
    perms=[]
    for p in permutations((1,2,4,8,16)):
        linear=[sum(bit for j,bit in enumerate(p) if v>>j&1) for v in range(32)]
        for delta in S:
            f=tuple(w^delta for w in linear)
            if set(map(f.__getitem__,S))==S and set(map(f.__getitem__,T))==T:
                perms.append(f)
    require(len(set(perms))==8,'incorrect group')
    return perms

def pairings(u):
    if not u:
        yield ()
        return
    a=min(u)
    for b in sorted(u-{a}):
        for suffix in pairings(u-{a,b}):
            yield ((a,b),)+suffix

def compatible(p,q):
    # Repeatedly merge endpoints. There must be a single equivalence class.
    classes={i:{i} for i in U}
    for a,b in p+q:
        union=classes[a]|classes[b]
        for j in union:
            classes[j]=union
    return len(classes[min(U)])==len(U)

def audit(stream):
    choices=list(pairings(U))
    require(len(choices)==105,'pairings')
    hits={p:sum(1<<i for i,q in enumerate(choices) if compatible(p,q)) for p in choices}
    g=group()
    seen=set()
    by_size=Counter()
    orders=0
    require(stream.read(12)==b'Q6P1'+bytes.fromhex('6900000006000006'),'header')
    while True:
        marker=stream.read(1)
        if marker==b'Z':
            break
        require(marker==b'M','missing M')
        m=stream.read(32)
        require(len(m)==32,'mate length')
        edges=[]
        holes=set()
        for v,w in enumerate(m):
            if w==255:
                if v not in S:
                    holes.add(v)
            else:
                require(v not in S and w in N[v] and m[w]==v,'mate error')
                if v<w:
                    edges.append((v,w))
        require(all(holes.isdisjoint(N[v]) for v in holes),'nonmaximal')
        # Use the image of the undirected edge set as the orbit key.
        images={tuple(sorted(min(f[x],f[y])*32+max(f[x],f[y]) for x,y in edges)) for f in g}
        rep=min(images)
        require(rep not in seen,'duplicate orbit')
        seen.add(rep)
        by_size[len(edges)]+=len(images)
        covered=0
        while True:
            marker=stream.read(1)
            if marker==b'E':
                break
            require(marker==b'C','missing C')
            data=stream.read(36)
            require(len(data)==36,'incomplete order')
            cuts=int.from_bytes(data[:4],'little')
            seq=data[4:]
            require(cuts.bit_count()==4 and set(seq)==V,'order')
            # Rotate so that the last edge is a cut, then split the word.
            j=cuts.bit_length()
            seq=seq[j:]+seq[:j]
            cuts=(cuts>>j)|((cuts<<(32-j))&0xffffffff)
            path_ends=[]
            start=0
            remaining=len(edges)
            for i,x in enumerate(seq):
                if cuts>>i&1:
                    require(i>start,'singleton')
                    path_ends.append(tuple(sorted((seq[start],x))))
                    start=i+1
                else:
                    y=seq[i+1]
                    require(y in N[x],'step')
                    if m[x]==y:
                        remaining-=1
            key=tuple(sorted(path_ends))
            require(not remaining and key in hits,'path endpoints or required edge')
            covered|=hits[key]
            orders+=1
        require(covered==(1<<105)-1,'missing pairing')
    require(stream.read()==b'','trailing bytes')
    return by_size,len(seen),orders

def main():
    expected=count_by_holes()
    print('Independent counts by size',dict(sorted(expected.items())),flush=True)
    with TemporaryDirectory() as td:
        gen=Path(td)/'gen'
        sp.run([os.environ.get('CXX','c++'),'-O3','-std=c++17',
                str(ROOT/'q6-proof'/'verify_interface.cpp'),'-o',gen],check=True)
        with sp.Popen([gen,'00000069','06000006','--emit'],stdout=sp.PIPE) as process:
            try:
                totals,reps,orders=audit(process.stdout)
            finally:
                process.stdout.close()
            require(process.wait()==0,'generator exited unsuccessfully')
    require(totals==expected,'census')
    require((sum(totals.values()),reps,orders)==(1883425,236216,1885965),'published counts')
    print('Verified',sum(totals.values()),'matchings,',reps,'orbits,',orders,'orders, 105 pairings per orbit.')

if __name__=='__main__':
    main()
