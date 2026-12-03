# Independent checks of the five-cube interface lemma

This directory contains a Burnside count of the port orbits and an edge-based integer programming check on selected internal matchings. The only input read from the main calculation is the human-readable list of required and optional port masks in `ports.csv`. The two programs that replay the saved checks require Python 3.10 or later and its standard library.

## Burnside count

For each of the 3,840 automorphisms obtained by a coordinate permutation and a binary translation, decompose the permutation of the 32 vertices into cycles. If a cycle has e even and o odd vertices, it contributes the factor (1 + x^e y^o) to a polynomial. A fixed subset is exactly a union of cycles. Its counts of even and odd vertices are the powers of x and y in that product. Terms of total degree above four can be discarded. The two parity classes can be exchanged by a translation, so the final counts are grouped by subset size and the smaller of the two parity counts. Burnside's lemma divides each sum of fixed-subset counts by 3,840.

| Required ports | Smaller parity class | Labelled subsets | Fixed-subset sum | Orbits |
|---:|---:|---:|---:|---:|
| 2 | 0 | 240 | 7,680 | 2 |
| 3 | 0 | 1,120 | 11,520 | 3 |
| 3 | 1 | 3,840 | 26,880 | 7 |
| 4 | 0 | 3,640 | 30,720 | 8 |
| 4 | 1 | 17,920 | 69,120 | 18 |
| 4 | 2 | 14,400 | 80,640 | 21 |

There are 59 orbits of 41,160 labelled subsets. This calculation takes no port table or orbit representatives as input.

## Physical-edge model

For each of the 59 rows in the port table, the calculation selected two inclusion-maximal matchings avoiding the required ports. The first saturates the smaller available parity class (12–14 edges). The second is selected from 96 deterministic greedy orders and has 10–12 edges. For each of these 118 matchings it solved a separate model for **every** external pairing of the full port set. There are 2,490 queries, including 1,680 with eight ports. These are independent spot checks of the exhaustive calculation over all internal matchings.

The integer model has one binary variable for each of the 80 physical edges of the five-cube. Force all prescribed matching edges. The selected physical degree must be one on ports and two elsewhere. Add the fixed external pairing, inspect the resulting components, and for each proper component of a disconnected candidate require at least two selected edges across its boundary. All external pairing edges are internal to some component of that candidate, so these inequalities preserve every feasible connected solution. Repeat until the augmented edge set is connected. As a negative control the solver also checks one unbalanced set containing three even and one odd ports. This is infeasible already by summing the physical degrees on both sides of the bipartition.

The saved positive certificates list the physical edge masks. The checker traces the actual paths, enforces their degrees and vertex disjointness, excludes leftover cycles, verifies matching inclusion, and checks that the induced pairing and the specified external pairing form one alternating cycle. It checks maximality and coverage of all external pairings separately for every selected matching. The 80 mask bits index the unordered cube edges in lexicographic order, with bit zero as the least significant bit.

## Reproduce

From this directory, replace `../ports.csv` with the path to the main calculation's port table if needed.

```sh
python3 burnside.py --check burnside.json
python3 verify_spots.py ../ports.csv milp-witnesses.json.gz --check milp-summary.json
```

To solve the queries again, use Python with NumPy and SciPy (generation used NumPy 2.3.5 and SciPy 1.17.0). SciPy's MILP interface calls the HiGHS solver. Different solver versions can select different valid witnesses.

```sh
python3 solve_spots.py ../ports.csv regenerated.json.gz
python3 verify_spots.py ../ports.csv regenerated.json.gz --check milp-summary.json
```
