#!/usr/bin/env python3
"""Reconstruct Table 2 transports by a direct, separate orbit calculation."""
from collections import Counter
import csv
from io import StringIO
from itertools import combinations, permutations
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent

def read(path):
    with (ROOT/path).open(encoding='ascii',newline='') as f:
        return list(csv.DictReader(f))

def mask(items):
    return '%08x'%sum(1<<j for j in items)

def decode(h):
    return tuple(i for i in range(32) if int(h,16)>>i & 1)

def check(b,msg):
    if not b:
        raise ValueError(msg)

def symmetries(S):
    # permute the coordinate bits from low to high, then translate by XOR.
    # A single pivot in S has to map to some target in S.
    for p in permutations(range(5)):
        tab=[sum(((v>>i)&1)<<p[i] for i in range(5)) for v in range(32)]
        for target in S:
            delta=tab[S[0]]^target
            f=tuple(y^delta for y in tab)
            if tuple(sorted(f[v] for v in S))==S:
                yield f,''.join(str(i) for i in p),delta

def expand(row):
    A=tuple(map(int,row['A'].split()))
    B=tuple(map(int,row['B'].split()))
    if row['type']=='colors':
        yield from combinations(A,len(A)-1)
    elif row['type']=='factor':
        for triple in combinations(B,3):
            yield tuple(sorted(A+triple))
    elif row['type']=='split':
        for a in combinations(A,2):
            for b in combinations(B,2):
                yield tuple(sorted(a+b))
    else:
        raise ValueError("rule")

def reconstruct():
    base=read('q6-proof/audited.csv')
    extras=read('additional.csv')
    catalog={}
    for typ,rows in [('base',base),('additional',extras)]:
        for i,row in enumerate(rows,1):
            key=(row['required'],row['extra'])
            check(key not in catalog,'repeated input')
            catalog[key]=(typ,i)
    buf=StringIO()
    out=csv.writer(buf,lineterminator='\n')
    out.writerow(['table2_row','required','chosen_extra','source','source_row',
                  'tested_extra','bit_images','xor_after_permutation'])
    count=Counter()
    used=set()
    for i,row in enumerate(read('choices.csv'),1):
        s=row['required']
        S=decode(s)
        group=list(symmetries(S))
        for T in expand(row):
            images={}
            for f,p,x in group:
                images.setdefault(tuple(sorted(f[t] for t in T)),(p,x))
            tested=[W for W in images if (s,mask(W)) in catalog]
            check(len(tested)==1,'unique audit required for '+s+' '+mask(T))
            W=tested[0]
            p,x=images[W]
            typ,k=catalog[s,mask(W)]
            if typ=='additional':
                check(W==min(images),'additional mask is not the least tuple')
            out.writerow([i,s,mask(T),typ,k,mask(W),p,x])
            count[typ]+=1
            used.add((typ,k))
    check(sum(count.values())==139,'number of choices')
    check({i for typ,i in used if typ=='additional'}==set(range(1,61)),'coverage')
    print('Choices by source',dict(count))
    print('Distinct rows used',dict(Counter(typ for typ,k in used)))
    return buf.getvalue()

if __name__=='__main__':
    expected=reconstruct()
    file=ROOT/'transport.csv'
    if sys.argv[1:]==['--print']:
        print(expected,end='')
    elif sys.argv[1:]:
        raise SystemExit('usage: python3 check_transport.py [--print]')
    else:
        check(file.read_text(encoding='ascii')==expected,'transport.csv mismatch')
        print('All transports verified.')
