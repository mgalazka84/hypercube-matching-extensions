# Hypercube matching extensions

Verification programs and data for *Minimizing interfiber edges in Hamilton cycles extending matchings in products with the five-cube*, by Marek Gałązka and Hanna Wdowicka.

The main calculation chooses a minimum set of edges across a six-cube cut **before** the internal matchings are given. For a product with the five-cube, the extra labels can vary between fibers. The product theorem uses 139 label choices for 31 classes of prescribed labels. The files below record how to check those choices, including the 60 additional rows beyond the base calculation.

| Part of the proof | Inputs and results | Program |
| --- | --- | --- |
| Local path covers, 59 classes | [masks](q6-proof/ports.csv), [counts](q6-proof/audited.csv) | [audit](q6-proof/audit.py) |
| Three endpoint cases | [counts and checksums](q6-proof/anchored/q5.csv) | [endpoint audit](q6-proof/anchored/check_q5.py) |
| Label sets for the product | [choices](choices.csv), [symmetries](transport.csv) | [label check](verify_choices.py), [transport check](check_transport.py) |
| All 60 additional rows | [masks and counts](additional.csv) | [audit](audit_extra.py), [second checker for row 37](check_sample.py) |
| Gluing and projection examples | [192-vertex cycle](triangles.json) | [pairings and projections](check_examples.py), [parity and paths](check_reductions.py) |

Download the source archive, extract it, and start with the [quick checks](#quick-checks). The three commands under [exhaustive verification](#exhaustive-verification) run the full computation. The [timing record](replay_summary.json) reports one complete run. The programs in [q6-proof](q6-proof/README.md) are unchanged from [the earlier six-cube calculation](https://github.com/mgalazka84/hypercube-matching-extensions/tree/09cbd5d5d090c0fa9c36c04ae33fc7fdbc1ead72/q6-proof). This release keeps the earlier examples and constructor available. The [MIT license](LICENSE) applies.

## Requirements

Run the commands below from the repository root on a 64-bit machine with Python 3.10 or later and a GCC- or Clang-compatible C++ compiler. The two certificate programs need C++17 and the independent counting program needs C++20. Use --jobs 1 to limit concurrent memory and CPU use. Certificate orders are generated and validated locally. The three runs generate 14,806,288,613 bytes in total, mostly passed through pipes. The endpoint check uses temporary files. No third-party Python packages or internet connection are needed for verification.

Use Linux or WSL with the supplied programs. Native Windows text mode can corrupt the binary certificate stream. If porting to a Windows C runtime, set stdout in the generator and stdin in the checker to binary mode before any certificate I/O. Use a byte-preserving pipe. No Windows-specific changes were made to the archived C++ files.

## Quick checks

```sh
python3 verify_choices.py
python3 check_transport.py
python3 check_examples.py
python3 check_reductions.py
python3 q6-proof/choose_ports.py
python3 q6-proof/crosschecks/burnside.py --check q6-proof/crosschecks/burnside.json
python3 q6-proof/crosschecks/verify_spots.py q6-proof/ports.csv q6-proof/crosschecks/milp-witnesses.json.gz --check q6-proof/crosschecks/milp-summary.json
```

The first command expands the 31 rows in choices.csv into 139 label choices. It checks disjointness, parity and size, the common-neighbor exception, the 59 orbits of prescribed sets, and coverage by the 60 additional rows and the base rows under symmetries preserving S. The second command reconstructs an explicit symmetry for every choice and checks transport.csv. The next two commands verify the examples and test the parity calculation in the comparison with Ren et al. and the construction on an even path. These tests alone do not prove the local covering lemmas.

Each row of transport.csv maps chosen_extra to tested_extra and fixes the set required. Columns containing masks or bit_images must be read as strings, including leading zeroes. The five characters of bit_images give the new positions of input bits 0 through 4, respectively. After permuting the five bits, XOR the resulting label with xor_after_permutation. The source row is numbered from 1, omitting the header, in q6-proof/audited.csv (base) or additional.csv (additional). Among the 139 choices, 26 use 25 distinct base rows and the other 113 use the 60 additional rows.

check_reductions.py does not invoke the C++ programs. For d = 1 it checks the coefficients in the hole counts for all balanced endpoint sets of sizes 2 and 4, all choices of t and its partner s, and every allowed internal neighbor of t. Edges disjoint from these vertices have equal contributions to the two parity classes. The script also checks a 32-vertex example and the path construction for r from 2 through 16. These tests are not a proof of Proposition 6 of Ren et al.

## Exhaustive verification

```sh
python3 q6-proof/audit.py --jobs 4 --output checked-base.csv
python3 q6-proof/anchored/check_q5.py --proof-dir q6-proof --jobs 3 --output checked-endpoints.csv
python3 audit_extra.py --jobs 4
```

The programs independently rebuild matching counts by size and compare them with the weighted orbit totals. The reference results are q6-proof/audited.csv, q6-proof/anchored/q5.csv and additional.csv. The additional audit compares both the generator and checker results with each stored row. To replay only one extra row, use e.g. python3 audit_extra.py --row 3. Rows are counted from one, excluding the header. The optional solver q6-proof/crosschecks/solve_spots.py needs NumPy and SciPy to regenerate the separate integer-programming sample. Those packages are unnecessary for checking the stored sample.

| Input | Rows | Sum of maximal matching counts | Matching orbits | Witness orders |
| --- | ---: | ---: | ---: | ---: |
| Base | 59 | 149106248 | 24192955 | 84716366 |
| Extra, d = 2 | 31 | 73160531 | 21937638 | 77252424 |
| Extra, d = 3 | 5 | 23561613 | 4089385 | 16357540 |
| Extra, d = 4 | 24 | 51396722 | 19080411 | 151946222 |
| All extra | 60 | 148118866 | 45107434 | 245556186 |

These sums are over rows, including repeated S with different extra labels. The endpoint calculations are separate. A single witness order can cover multiple pairings.

## Second checker for an eight-endpoint row

Run the following command separately from the full replay.

    python3 check_sample.py

It compiles only the generator, then checks row 37 of additional.csv using a separate Python implementation of path validation, pairing compatibility, orbit counting and the maximal-matching census. The masks are 00000069 and 06000006. The expected counts by size are 28,680 at size 10, 676,056 at 11 and 1,178,689 at 12. It must report 236,216 orbits, 1,885,965 orders and all 105 pairings for each orbit. This test is specific to this one row. Its elapsed time and stream are excluded from the three-run totals.

## Timing and stream size

The file replay_summary.json records the verification environment, workload and elapsed times, including compilation. The runs were performed successively. These numbers characterize a single replay. For O orbits and W orders in one row, a stream contains exactly `13 + 34*O + 37*W` bytes. Its header consists of four bytes identifying Q6P1 and two four-byte masks. The stream ends in Z. Each matching has a marker M, 32 mate bytes and a closing E, plus its orders. Each order has a marker C, a four-byte deletion mask and 32 labels. The generator and checker use little-endian masks. Only the endpoint audit writes whole temporary streams. The other audits pass the bytes directly to the checker.

## Encodings

A five-cube label is an integer from 0 to 31. In a hexadecimal mask, bit j encodes membership of label j. The columns required and extra represent S and T. Table 2 lists colors in decimal. The rule colors takes all d-subsets of A. The CSV headers A and B denote the first and second lists. The rule factor uses the single entry in the first list together with each three-subset of the second. The rule split takes two labels from each list. Each extra mask in additional.csv is the lexicographically least increasing tuple in its orbit under the stabilizer of S, with orbits covered by the file q6-proof/ports.csv omitted.

The list in triangles.json is cyclic. Vertex `32*x+s` has fiber x and label s. In the drawing of the two triangles, u,v,w,z,x,y are numbered 0,1,2,3,4,5. The prescribed perfect matching is used at 0 and 3. The two triangles use colors 4,8,16. Each fiber has the 14 prescribed edges with XOR difference 2 that avoid labels 0 and 3. check_examples.py checks all 192 vertices, the closing edge, the prescribed internal matchings, the full external edge set and the uniqueness of the base perfect matching.

## Files and integrity

SHA256SUMS covers the supplied code and input files. On systems with sha256sum run `sha256sum -c SHA256SUMS`. There is no need to retain the temporary witness streams. The authors used OpenAI ChatGPT and Codex to assist with code, writing and mathematical checks.

## Earlier six-cube calculations

The [six-cube constructor](q6-proof/extend_q6.cpp) finds a Hamilton cycle containing an individual matching. The [instructions](q6-proof/README.md) give an example. See also the [constructor benchmark](q6-proof/constructor-benchmark/README.md), [resource measurements](q6-proof/measurements.md), [Burnside and integer-programming checks](q6-proof/crosschecks/README.md) and [endpoint checks](q6-proof/anchored/README.md).

The optional path data below concern a separate experiment on near-perfect matchings of the six-cube.

### Witness data

The input contains 256 reproducibly generated near-perfect matchings of the 6-cube. Each has 31 edges and two uncovered vertices. The input covers 128 matchings whose uncovered vertices are distance three apart, and 128 at distance five. Every coordinate occurs in at least four matching edges. The generator rejects equivalent matchings under every cube automorphism fixing the unordered pair of uncovered vertices. Between the two distance groups equivalence is impossible.

For each matching the certificates cover every unordered pair of opposite-parity terminals with at least one uncovered terminal. There are 63 such pairs, since each hole contributes 32 possible targets and the pair of holes is common to both. The certificate file therefore contains 16,128 explicitly listed Hamilton paths. The selected matchings form a constrained sample, and the proof by direct certificate inspection applies only to these inputs and their isomorphic images.

### Checking the stored paths

Python 3.10 or later suffices for checking. In the directory containing the files run:

```sh
python3 verify.py instances.txt paths.txt.gz
```

The checker verifies every vertex and edge of every path, membership of the prescribed matching, the endpoints and complete coverage of the terminal pairs. It also checks the matching and coordinate frequency restrictions.

### Reproducing the search

The recorded generation used CPython 3.12. The witness program requires a GNU-compatible C++17 compiler. The generator defaults to seed 20261203 and 128 accepted matchings at each hole distance. Its distribution is not uniform.

```sh
python3 generate.py --output regenerated-instances.txt
c++ -std=c++17 -O3 witness.cpp -o witness
./witness < regenerated-instances.txt > regenerated-paths.txt
python3 verify.py regenerated-instances.txt regenerated-paths.txt
```

The generator obtained the two groups from 1,250 and 3,039 draws respectively. It excludes isomorphic duplicates by applying every admissible coordinate permutation and the translations by zero and by the second hole. These are all automorphisms preserving the unordered hole pair because the automorphisms of a cube consist of coordinate permutations and translations. The generator performs the orbit comparison in addition to seed-based reproducibility.

For a prescribed path with uncovered first endpoint, each vertex must have total degree two except its two terminals, of degree one. Subtracting the mandatory matching leaves a bipartite degree-constrained matching problem. On the first endpoint's side of the bipartition each vertex needs one additional edge. When the second hole is internal, it needs two additional edges and is represented by two columns. The covered target needs zero. When the second hole is the target, every vertex on that side needs one additional edge. The program generates residual matchings using augmenting paths with deterministic pseudorandom orderings, skips mandatory edges, and accepts a completion if following it from the initial endpoint visits all 64 vertices. A search timeout is reported as unresolved. Only positive witnesses are used in this experiment.

The generator represents cube vertices by 0 to 63 (six binary coordinates). An instance line stores the two holes followed by 31 integers of the form 64x + y for matching edges xy. A certificate line stores the zero-based instance index, the two ordered endpoints, the number of completion attempts, and the 64 vertices in traversal order. The attempt counts are search diagnostics. The independent checker uses the paths as the certificates.

### Results

| Hole distance | Matchings | Terminal pairs per matching | Verified paths |
|---|---:|---:|---:|
| 3 | 128 | 63 | 8,064 |
| 5 | 128 | 63 | 8,064 |

Across the sample, 33 matchings have sorted direction counts (5,5,5,5,5,6). The search checked 115,499 candidate degree completions. The median was 5 attempts per endpoint pair and the maximum was 97.
