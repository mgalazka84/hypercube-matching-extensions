# Finite interface check for Hamiltonian extension in the six-cube

Computational supplement to the work of Marek Gałązka and Hanna Wdowicka. This directory contains the finite calculation in the proof for all matchings of the six-dimensional hypercube. Vertices of a halfcube are the integers 0 through 31. Two vertices are adjacent exactly when their five-bit labels differ in one bit. In a hexadecimal mask, bit number `v` denotes vertex `v`.

## Reproduction

From this directory use Python 3.10+ and a GCC- or Clang-compatible C++ compiler. The independent census needs C++20. The other programs use C++17.

```sh
python3 audit.py --jobs 4 --output checked-audit.csv
```

This command checks the 59 symmetry orbits, rebuilds the independent census of maximal matchings by size, generates the witnesses and passes them through a pipe to a separately implemented validator. The validator reads the surviving cube edges directly, tests coverage of all external pairings and recomputes orbit weights. It checks representatives for uniqueness and verifies the weighted counts against the independent census within every matching size. It compares its five output columns against `audited.csv`. The transient witness stream is several gigabytes and does not have to be saved. Set `--jobs 1` for the lowest concurrent memory use.

For the generator and its built-in checks alone, run the following command.

```sh
python3 replay.py --jobs 4 --output checked-search.csv
```

The seven output columns are the two masks, the order of their simultaneous stabilizer, the number of auxiliary port pairings, the total number of maximal internal matchings before symmetry reduction, the number of representatives checked, and the number of witness orders. Counts are summed over the chosen port configurations. The generator compares these against `expected.csv`.

The required sets are the two-vertex subsets having one parity class, all three-vertex subsets, and all four-vertex subsets. Their 59 orbits cover 41,160 distinct labelled sets in the halfcube. The analytic part of the proof handles the empty set, single ports and two ports of opposite parities. The other column in `ports.csv` supplies the extra crossing positions shared by the two halfcubes. All extra positions in any one row have the same parity. Their addition balances the full set of ports.

## Additional independent checks

* [Small-cube base cases](anchored/README.md) check the uncovered-endpoint property for dimensions 2 through 5, including paths whose second endpoint is covered.
* [Burnside count and binary integer model](crosschecks/README.md) recount the 59 symmetry orbits from the permutation cycles and check all external pairings for two selected maximal matchings in each type. The 2,490 stored edge masks can be checked using the Python standard library.
* [Resource measurements](measurements.md) cover the full audit, compilation, hardware and memory accounting. The [constructor benchmarks](constructor-benchmark/README.md) use 8,000 fixed-seed inputs across eight matching sizes.

## Construct a cycle for a given matching

`extend_q6.cpp` is a companion program for constructing a concrete 64-vertex cycle. The input is one prescribed edge per line as two integers from 0 to 63. Its output lists the vertices in cyclic order. The last vertex is adjacent to the first. The program checks the order against the original input before returning it.

```sh
c++ -O3 -std=c++17 extend_q6.cpp -o extend_q6
./extend_q6 < example_matching.txt
./extend_q6 --self-test
```

The example is a maximal 29-edge matching with direction counts 5, 6, 5, 5, 4 and 4 (least-significant bit first). Its six uncovered vertices are 14, 31, 38, 40, 43 and 57. The constructor uses a separate backtracking search on the 64 vertices. The universal proof is checked by the exhaustive `audit.py` or `replay.py` calculation and the analytic argument in the article.

## How the auxiliary labels are chosen

For a fixed required set S, let a and b be its larger and smaller parity-class sizes. If a equals b, the extra mask is zero. Otherwise the extra set R contains exactly a−b labels of the underrepresented parity outside S. The same choice serves every matching and every query for that row. The verification reads the two masks from `ports.csv`. The masks are explicit witnesses for the existence of a suitable set; the proof can be replayed without reproducing the selection process.

The following description reconstructs all choices in the table. Treat the labels as the integers 0 through 31 and write xor for bitwise exclusive OR.

* If S has only one parity and two vertices, take R = {x xor 1 : x in S}. For three vertices take R = {x xor 31 : x in S}.
* If S has four vertices all of the same parity, use x xor 1 for the five required masks `00000069`, `00000229`, `00000429`, `01000029`, and `00009009`. For the other three representatives use x xor 31. These recorded choices passed the exhaustive check.
* For mixed unbalanced S, first maximize the number of cube symmetries preserving S and the candidate R setwise. If R has one member, next minimize its total Hamming distance to S. If R has two members, next maximize their mutual Hamming distance and then maximize the number whose bitwise antipodes lie in S. Resolve remaining ties by the increasing tuple of labels in R.

Given a labelled set outside the table, take any cube symmetry mapping its representative to the desired set and apply the same map to R. The verifier checks all query pairings, so the lexicographic selection of a matching under symmetries preserving both masks does not restrict queries.

To reconstruct the 59 archived extra masks, run `python3 choose_ports.py`. The exhaustive audit verifies each reconstructed choice for every permitted input.

## What the calculation checks

Fix one row with required positions `S` and extra positions `R`. Let `W = S ∪ R`. The internal matching may contain any cube edges avoiding `S`; these edges may meet `R`. The verifier enumerates maximal matchings in the subgraph induced by the vertices outside `S`. Every internal matching can be enlarged to one of these. The stabilizer of both masks acts on internal matchings. The verifier retains the lexicographically least mate array in each orbit, encoding an unmatched vertex by 32 for this comparison.

For each retained matching and each perfect pairing `p` on `W`, the target is a spanning path cover containing the internal matching such that joining its path ends by `p` gives one cycle. The edges of `p` are virtual and can join nonadjacent labels. The search contracts the paths formed by the internal matching and the virtual edges. These paths have at most four vertices because ordinary matching edges avoid `S` and cannot join two optional positions. It joins the resulting blocks by cube edges to obtain a 32-vertex cyclic ordering.

Each successful witness is checked vertex by vertex. After cutting the virtual edges in that ordering, the induced pairing `q` can serve many different queries. The verifier marks every `p` whose union with `q` is connected. Each row terminates successfully only after this covers every auxiliary pairing for every representative.

Using this property on one side of the coordinate cut produces a spanning path cover there. Use its pairing as the query on the other side. The path covers and the crossing edges of `W` form one Hamilton cycle extending the original matching.

## Witness stream for a separate checker

To generate raw certificates for a single row:

```sh
c++ -O3 -std=c++17 verify_interface.cpp -o verify_interface
./verify_interface 0000000f 00000000 --emit > examples.bin
```

The stream is intended for a pipe; saving streams for all rows requires several gigabytes. The summary goes to standard error in this mode. The stream begins with ASCII `Q6P1`, then two unsigned 32-bit little-endian port masks. An `M` record contains the 32-byte mate array in increasing vertex order, with byte 255 for an unmatched vertex. Each `C` record supplies a 32-bit little-endian cut mask and 32 vertex labels in cyclic order. Bit `i` of the cut mask marks the edge from position `i` to position `(i+1) mod 32` as virtual. The `E` byte ends the current matching and `Z` ends the whole stream.
