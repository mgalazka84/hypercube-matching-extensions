# Every Matching of the 6-Cube Extends to a Hamilton Cycle

Computational materials for the manuscript by Marek Gałązka and Hanna Wdowicka. The source code is distributed under the [MIT License](LICENSE).

The [finite proof for the 6-cube](q6-proof/README.md) reduces a coordinate cut to a path-cover problem in its two five-dimensional halves. The exhaustive calculation treats 59 boundary configurations. It checks 84,716,366 path-cover witnesses for 24,192,955 representatives of maximal internal matchings. A separate program verifies the witnesses and the number of labelled matchings represented in each class. The paper handles the remaining dense matchings analytically. The result establishes the cyclic extension property for every matching of the six-dimensional hypercube.

From the repository root, reproduce the finite proof and its independent verification with:

```sh
python3 q6-proof/audit.py --jobs 4 --output checked-audit.csv
```

To produce a Hamilton cycle for an individual matching, compile the [cycle constructor](q6-proof/extend_q6.cpp). An example run is given in the [verification instructions](q6-proof/README.md).

The files in the repository root also preserve an earlier collection of explicit Hamilton paths for selected six-dimensional near-perfect matchings, described below. This optional set supports the prescribed-endpoint examples in the paper.

## Additional checks of the proof

The supplement includes an [independent Burnside count and integer-programming checks](q6-proof/crosschecks/README.md), [exhaustive endpoint checks through dimension five](q6-proof/anchored/README.md), [full-audit resource measurements](q6-proof/measurements.md), and a [benchmark for the cycle constructor](q6-proof/constructor-benchmark/README.md). Each check has a reproducible command.

## Witness data

The input contains 256 reproducibly generated near-perfect matchings of the 6-cube. Each has 31 edges and two uncovered vertices. The input covers 128 matchings whose uncovered vertices are distance three apart, and 128 at distance five. Every coordinate occurs in at least four matching edges. The generator rejects equivalent matchings under every cube automorphism fixing the unordered pair of uncovered vertices. Between the two distance groups equivalence is impossible.

For each matching the certificates cover every unordered pair of opposite-parity terminals with at least one uncovered terminal. There are 63 such pairs, since each hole contributes 32 possible targets and the pair of holes is common to both. The certificate file therefore contains 16,128 explicitly listed Hamilton paths. The selected matchings form a constrained sample, and the proof by direct certificate inspection applies only to these inputs and their isomorphic images.

## Checking the stored paths

Python 3.10 or later suffices for checking. In the directory containing the files run:

```sh
python3 verify.py instances.txt paths.txt.gz
```

The checker verifies every vertex and edge of every path, membership of the prescribed matching, the endpoints and complete coverage of the terminal pairs. It also checks the matching and coordinate frequency restrictions.

## Reproducing the search

The recorded generation used CPython 3.12. The witness program requires a GNU-compatible C++17 compiler. The generator defaults to seed 20261203 and 128 accepted matchings at each hole distance. Its distribution is not uniform.

```sh
python3 generate.py --output regenerated-instances.txt
c++ -std=c++17 -O3 witness.cpp -o witness
./witness < regenerated-instances.txt > regenerated-paths.txt
python3 verify.py regenerated-instances.txt regenerated-paths.txt
```

The generator obtained the two groups from 1,250 and 3,039 draws respectively. It excludes isomorphic duplicates by applying every admissible coordinate permutation and the translations by zero and by the second hole. These are all automorphisms preserving the unordered hole pair because the automorphisms of a cube consist of coordinate permutations and translations. The generator performs the orbit comparison in addition to seed-based reproducibility.

For a prescribed path with uncovered first endpoint, each vertex must have total degree two except its two terminals, of degree one. Subtracting the mandatory matching leaves a bipartite degree-constrained matching problem. On the first endpoint's side of the bipartition each vertex needs one additional edge. When the second hole is internal, it needs two additional edges and is represented by two columns; the covered target needs zero. When the second hole is the target, every vertex on that side needs one additional edge. The program generates residual matchings using augmenting paths with deterministic pseudorandom orderings, skips mandatory edges, and accepts a completion if following it from the initial endpoint visits all 64 vertices. A search timeout is reported as unresolved. Only positive witnesses are used in this experiment.

The generator represents cube vertices by 0 to 63 (six binary coordinates). An instance line stores the two holes followed by 31 integers of the form 64x + y for matching edges xy. A certificate line stores the zero-based instance index, the two ordered endpoints, the number of completion attempts, and the 64 vertices in traversal order. The attempt counts are search diagnostics; the independent checker uses the paths as the certificates.

## Results

| Hole distance | Matchings | Terminal pairs per matching | Verified paths |
|---|---:|---:|---:|
| 3 | 128 | 63 | 8,064 |
| 5 | 128 | 63 | 8,064 |

Across the sample, 33 matchings have sorted direction counts (5,5,5,5,5,6). The search checked 115,499 candidate degree completions. The median was 5 attempts per endpoint pair and the maximum was 97.
