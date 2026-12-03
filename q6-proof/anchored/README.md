# Anchored Hamilton paths in the small cubes

For each dimension from 2 through 5, every matching that avoids a specified vertex $u$ extends to a Hamilton path from $u$ to every vertex $v$ of opposite parity. The matching may cover $v$. This checks a base case used in the paper. Fink and Hotmar previously reported this property through dimension 5 in Observation 16 of their full paper ([arXiv:2501.19029](https://arxiv.org/pdf/2501.19029)). Translation by bitwise XOR with $u$ allows the programs to fix the anchor at zero.

## Dimensions 2, 3 and 4

Run from this directory using Python 3.10 or later.

```sh
python3 check_small.py
```

The Python program generates every simple spanning path starting at zero, checks its vertices and cube edges, and indexes it by its edge set and last vertex. A second recursion enumerates every matching of the cube with vertex zero deleted. It takes the least remaining vertex and either leaves it uncovered or pairs it with an available neighbor. These disjoint choices generate each matching exactly once. For each matching and odd terminal the program selects one of the enumerated paths and checks that it has the required terminal and contains the matching. The digests in `small.csv` are formed from the matching masks and selected vertex orders. This calculation uses the Python standard library and takes less than a second on the test machine.

| Dimension | Matchings avoiding zero | Odd terminals | Endpoint queries | Queries with covered terminal |
|---|---:|---:|---:|---:|
| 2 | 3 | 2 | 6 | 2 |
| 3 | 42 | 4 | 168 | 84 |
| 4 | 14,721 | 8 | 117,768 | 69,180 |

## Dimension 5

The following command uses the three C++ sources in the six-cube supplement. Set `--proof-dir` to the directory containing `verify_interface.cpp`, `check_stream.cpp` and `count_maximal.cpp`.

```sh
python3 check_q5.py --proof-dir .. --jobs 3
```

In this dimension coordinate permutations allow the second terminal to be fixed in turn at 1, 7 and 31, for Hamming distance 1, 3 and 5 from the anchor. For each target the generator adjoins a temporary edge joining it to zero. A Hamilton cycle containing this edge gives a Hamilton path upon its deletion. The temporary edge may be a cube edge or may join nonneighbors. Since zero is uncovered, it cannot be an edge of the prescribed matching. The construction permits a prescribed edge at the other terminal.

The matching census counts all inclusion-maximal matchings in the graph with zero deleted. Every matching avoiding zero is contained in such a matching, so its Hamilton-path extension follows from the same witness. The independent stream checker inspects each complete vertex order, including its endpoint pair and prescribed edges. It also checks coverage of the local matching orbits against a separately computed census. The three SHA-256 digests in `q5.csv` identify the complete binary witness streams; they are checked on replay. The temporary streams are discarded after verification. With three jobs, compilation, regeneration and independent verification together took 22.35 seconds on the test machine. Running with `--jobs 1` reduces peak temporary storage.

| Distance | Representative terminal | Raw maximal matchings | Matching orbits and verified paths |
|---|---:|---:|---:|
| 1 | 1 | 24,279,849 | 1,012,409 |
| 3 | 7 | 24,279,849 | 2,024,270 |
| 5 | 31 | 24,279,849 | 202,608 |

The same 24,279,849 maximal matchings occur in each row. The stabilizer of the chosen target differs between rows.
